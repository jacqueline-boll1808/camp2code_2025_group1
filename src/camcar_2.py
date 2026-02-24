# src/camcar_2.py

import threading
import time
import requests
import cv2
import numpy as np
import math


class CamCar:
    """
    Vision-Pipeline (permanent im eigenen Thread):
      - MJPEG lesen
      - Resize + Rotation
      - ROI (oben/unten) anwenden
      - HSV -> inRange -> Median (nur auf ROI)
      - Canny (nur auf ROI)
      - Hough (nur auf ROI), Koordinaten ins Vollbild
      - HARTE ROI-Filterung der Linien
      - VP -> Winkel (70%-Referenz)
      - Overlay serverseitig (Crop/Ref, Linien, VP, Text)
      - Streams:
          /video_stream      -> rotiertes Original
          /filtered_stream   -> Edges + Overlay
          /preproc_stream    -> Vorverarbeitetes Bild (vor Canny/Hough)
    """

    def __init__(self,
                 stream_url="http://192.168.0.44:8080/?action=stream",
                 frame_width=320,
                 frame_height=240,
                 rotate_degrees=180,
                 reject_deg=4.0):

        # Streaming / Geometrie
        self.stream_url = stream_url
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.rotate_degrees = rotate_degrees
        self.reject_deg = reject_deg

        # ROI-Parameter:
        #   crop_top_frac    = Anteil von oben, der abgeschnitten wird (z.B. 0.20 -> oberste 20% weg)
        #   crop_bottom_frac = Anteil von unten, der abgeschnitten wird (z.B. 0.10 -> unterste 10% weg)
        self.crop_top_frac = 0.20
        self.crop_bottom_frac = 0.10

        # Pipeline Outputs
        self.proc_frame = None      # rotiertes Original (BGR)
        self.proc_edges = None      # Edges als Vollbild (ROI eingesetzt, Rest schwarz)
        self.proc_pre = None        # Vorverarbeitetes Bild (Median/Mask) als Vollbild (BGR)
        self.proc_lines = []        # Linien (x1,y1,x2,y2,m,c,length2) im Vollbild
        self.proc_vp = None         # VP (x,y)
        self.proc_angle = None      # Winkel in deg (ASCII-sicher)

        # Letzte ROI-Positionen (für Overlay-Bindung)
        self.last_y_top = 0
        self.last_y_bot = 0
        self.last_y_ref = 0

        # Reader State
        self.latest_frame = None
        self._stop = False

        # Threads starten
        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._processing_loop, daemon=True).start()

    # ===========================================================
    # MJPEG Reader
    # ===========================================================
    def _reader(self):
        buf = b""
        while not self._stop:
            try:
                r = requests.get(self.stream_url, stream=True, timeout=2)
                for chunk in r.iter_content(1024):
                    if self._stop:
                        break
                    if not chunk:
                        continue
                    buf += chunk
                    a = buf.find(b'\xff\xd8')
                    b = buf.find(b'\xff\xd9')
                    if a != -1 and b != -1 and b > a:
                        jpg = buf[a:b+2]
                        buf = buf[b+2:]
                        img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
                        if img is not None:
                            self.latest_frame = img
            except Exception:
                time.sleep(0.05)

    # ===========================================================
    # Processing Loop
    # ===========================================================
    def _processing_loop(self):
        while not self._stop:
            self.process()
            time.sleep(0.02)  # ~50 FPS

    # ===========================================================
    # ONE PIPELINE STEP
    # ===========================================================
    def process(self):
        frame = self._prepare_frame()
        if frame is None:
            self.proc_frame = None
            self.proc_edges = None
            self.proc_pre = None
            self.proc_lines = []
            self.proc_vp = None
            self.proc_angle = None
            return

        # rotiertes/skal. Original (für /video_stream)
        self.proc_frame = frame.copy()

        # ---------- HSV (auf Vollbild) ----------
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(
            hsv,
            np.array([90, 0, 0], dtype=np.uint8),
            np.array([120, 255, 255], dtype=np.uint8)
        )

        H, W = mask.shape[:2]

        # ---------- ROI-Grenzen ----------
        # crop_top_frac = Anteil von oben, der abgeschnitten wird
        # crop_bottom_frac = Anteil von unten, der abgeschnitten wird
        y_top = int(self.crop_top_frac * H)
        y_bot = int((1.0 - self.crop_bottom_frac) * H)

        # Safety (kein Überlappen)
        y_top = max(0, min(y_top, H - 2))
        y_bot = max(y_top + 1, min(y_bot, H - 1))

        # Für Overlay binden
        self.last_y_top = y_top
        self.last_y_bot = y_bot
        self.last_y_ref = int(0.7 * H)  # 70%-Referenz für Winkel

        # ---------- ROI ausschneiden ----------
        roi = mask[y_top:y_bot, :]

        # ---------- Vorverarbeitung im ROI ----------
        median_blurred = cv2.medianBlur(roi, 13)
        edges_crop = cv2.Canny(median_blurred, 100, 200)

        # ---------- Preproc (vor Canny/Hough) als Vollbild speichern ----------
        pre_full = np.zeros_like(mask)
        pre_full[y_top:y_bot, :] = median_blurred
        # Für MJPEG -> BGR
        self.proc_pre = cv2.cvtColor(pre_full, cv2.COLOR_GRAY2BGR)

        # ---------- Edges als Vollbild speichern ----------
        edges_full = np.zeros_like(mask)
        edges_full[y_top:y_bot, :] = edges_crop
        self.proc_edges = edges_full

        # ---------- Hough nur im ROI ----------
        raw = cv2.HoughLinesP(
            edges_crop, 1, np.pi/180,
            threshold=20,
            minLineLength=20,
            maxLineGap=10
        )

        # ---------- Linien (ROI -> Vollbild) + HARTE ROI-Filterung ----------
        remapped = []
        if raw is not None:
            for L in raw:
                x1, y1, x2, y2 = L[0]
                y1_full = y1 + y_top
                y2_full = y2 + y_top

                # Harte ROI-Grenzen: nichts außerhalb zeigen
                if y1_full < y_top or y1_full > y_bot:
                    continue
                if y2_full < y_top or y2_full > y_bot:
                    continue

                remapped.append([[int(x1), int(y1_full), int(x2), int(y2_full)]])

        raw = np.array(remapped, dtype=np.int32) if remapped else None

        # ---------- Linien filtern (Neigung, Mindestlänge, Top-K) ----------
        self.proc_lines = self._filter_lines(raw)

        # ---------- VP & Winkel ----------
        segs = [np.array([[x1, y1], [x2, y2]]) for x1, y1, x2, y2, *_ in self.proc_lines]
        vp = self._calc_vp(segs)
        self.proc_vp = None if vp is None else vp.astype(int)
        self.proc_angle = self._calc_angle(self.proc_vp)

    # ===========================================================
    # Resize + Rotation
    # ===========================================================
    def _prepare_frame(self):
        if self.latest_frame is None:
            return None
        img = cv2.resize(self.latest_frame, (self.frame_width, self.frame_height))
        if self.rotate_degrees == 90:
            img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        elif self.rotate_degrees == 180:
            img = cv2.rotate(img, cv2.ROTATE_180)
        elif self.rotate_degrees == 270:
            img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
        return img

    # ===========================================================
    # Line filtering
    # ===========================================================
    def _filter_lines(self, raw):
        if raw is None:
            return []
        MIN_M = math.tan(math.radians(self.reject_deg))
        MAX_M = math.tan(math.radians(90 - self.reject_deg))

        out = []
        for L in raw:
            x1, y1, x2, y2 = L[0]
            dx = x2 - x1
            dy = y2 - y1
            m = 1e9 if dx == 0 else dy / dx

            if not (MIN_M <= abs(m) <= MAX_M):
                continue

            length2 = dx*dx + dy*dy
            if length2 < 25*25:
                continue

            c = y2 - m * x2
            out.append([x1, y1, x2, y2, m, c, length2])

        out.sort(key=lambda x: x[6], reverse=True)
        return out[:10]  # Top-10 längste Segmente

    # ===========================================================
    # VP from lines
    # ===========================================================
    @staticmethod
    def _perp(a):
        return np.array([-a[1], a[0]])

    def _calc_vp(self, segs):
        if not segs:
            return None
        ints = []
        for i, s1 in enumerate(segs):
            for j, s2 in enumerate(segs[i+1:], start=i+1):
                da = s1[0] - s1[1]
                db = s2[0] - s2[1]
                dp = s1[0] - s2[0]
                dap = self._perp(da)
                denom = np.dot(dap, db)
                if denom == 0:
                    continue
                num = np.dot(dap, dp)
                pt = (num/denom)*db + s2[0]
                ints.append(pt)
        if not ints:
            return None
        return np.median(np.array(ints), axis=0)

    # ===========================================================
    # Angle
    # ===========================================================
    def _calc_angle(self, vp):
        if vp is None:
            return None
        mid_x = int(self.frame_width * 0.5)
        mid_y = int(self.frame_height * 0.7)  # 70%-Referenz
        dx = vp[0] - mid_x
        dy = max(1.0, abs(vp[1] - mid_y))
        sign = 1 if dx >= 0 else -1
        return sign * math.degrees(math.atan2(abs(dx), dy))

    # ===========================================================
    # Overlay (serverseitig)
    # ===========================================================
    def _draw_overlay(self, base_img):
        """
        Zeichnet:
          - Crop-Linie oben/unten (weiß, an last_y_top/bot gebunden)
          - 70%-Referenzlinie (orange, an last_y_ref gebunden)
          - gefilterte Linien (gelb)
          - VP (magenta)
          - Text unten links (ASCII: VP, Angle deg, Lines)
        """
        if len(base_img.shape) == 2:
            out = cv2.cvtColor(base_img, cv2.COLOR_GRAY2BGR)
        else:
            out = base_img.copy()

        H, W = out.shape[:2]

        # Pipeline-gebundene Positionen (Fallbacks nur initial)
        y_crop_top = getattr(self, "last_y_top", int(0.20 * H))
        y_crop_bot = getattr(self, "last_y_bot", int(0.90 * H))
        y_ref      = getattr(self, "last_y_ref", int(0.70 * H))

        # Crop-Linien
        cv2.line(out, (0, y_crop_top), (W - 1, y_crop_top), (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(out, "crop top", (6, max(14, y_crop_top - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1, cv2.LINE_AA)

        cv2.line(out, (0, y_crop_bot), (W - 1, y_crop_bot), (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(out, "crop bot", (6, max(14, y_crop_bot - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1, cv2.LINE_AA)

        # Ref-Linie (70%-Referenz für Winkel)
        cv2.line(out, (0, y_ref), (W - 1, y_ref), (0, 200, 255), 1, cv2.LINE_AA)
        cv2.putText(out, "ref", (6, max(14, y_ref - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0,200,255), 1, cv2.LINE_AA)

        # Linien (gelb)
        for (x1, y1, x2, y2, *_ ) in (self.proc_lines or []):
            cv2.line(out, (x1, y1), (x2, y2), (0, 255, 255), 3, cv2.LINE_AA)

        # VP (magenta)
        vp_txt = "VP: -"
        if self.proc_vp is not None:
            cx, cy = int(self.proc_vp[0]), int(self.proc_vp[1])
            cv2.circle(out, (cx, cy), 5, (255, 0, 255), -1, cv2.LINE_AA)
            vp_txt = f"VP: ({cx}, {cy})"

        # Text (ASCII)
        angle_txt = "Angle: -"
        if self.proc_angle is not None:
            angle_txt = f"Angle: {self.proc_angle:.2f} deg"

        lines_txt = f"Lines: {len(self.proc_lines or [])}"

        # Textbox unten links
        pad = 6
        line_h = 18
        x = 6
        y_base = H - 6

        text_candidates = (vp_txt, angle_txt, lines_txt)
        box_w = max(len(s) for s in text_candidates) * 9 + pad * 2
        box_h = line_h * 3 + pad * 2

        overlay = out.copy()
        cv2.rectangle(overlay, (x, y_base - box_h), (x + box_w, y_base), (0, 0, 0), -1)
        out[y_base - box_h:y_base, x:x + box_w] = cv2.addWeighted(
            overlay[y_base - box_h:y_base, x:x + box_w],
            0.55,
            out[y_base - box_h:y_base, x:x + box_w],
            0.45,
            0
        )

        cv2.putText(out, vp_txt,    (x + pad, y_base - pad - line_h * 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1, cv2.LINE_AA)
        cv2.putText(out, angle_txt, (x + pad, y_base - pad - line_h),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1, cv2.LINE_AA)
        cv2.putText(out, lines_txt, (x + pad, y_base - pad),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1, cv2.LINE_AA)

        return out

    # ===========================================================
    # Utilities / Status
    # ===========================================================
    def get_raw_frame(self):
        return self.proc_frame

    def get_status(self):
        return {
            "vp": None if self.proc_vp is None else [int(self.proc_vp[0]), int(self.proc_vp[1])],
            "angle": self.proc_angle,
            "lines": [
                {"x1": int(x1), "y1": int(y1), "x2": int(x2), "y2": int(y2)}
                for (x1, y1, x2, y2, *_ ) in (self.proc_lines or [])
            ],
            "lines_count": len(self.proc_lines)
        }

    # ===========================================================
    # MJPEG Streams
    # ===========================================================
    def generate_rotated_stream(self):
        while True:
            if self.proc_frame is None:
                time.sleep(0.02)
                continue
            ok, jpeg = cv2.imencode(".jpg", self.proc_frame)
            if ok:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" +
                       jpeg.tobytes() + b"\r\n\r\n")

    def generate_filtered_stream(self):
        """Edges + Overlay (Linien, VP, Crop/Ref, Text)"""
        while True:
            if self.proc_edges is None:
                time.sleep(0.02)
                continue
            vis = self._draw_overlay(self.proc_edges)
            ok, jpeg = cv2.imencode(".jpg", vis)
            if ok:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" +
                       jpeg.tobytes() + b"\r\n\r\n")

    def generate_preproc_stream(self):
        """Vorverarbeitetes Bild (vor Canny/Hough)"""
        while True:
            if getattr(self, "proc_pre", None) is None:
                time.sleep(0.02)
                continue
            ok, jpeg = cv2.imencode(".jpg", self.proc_pre)
            if ok:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" +
                       jpeg.tobytes() + b"\r\n\r\n")

    def stop(self):
        self._stop = True