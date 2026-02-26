# src/camcar_2_polygon.py

import threading
import time
import requests
import cv2
import numpy as np
import math
from src.basecar import BaseCar

class CamCar(BaseCar):
    """
    Vision-Pipeline (Polygon-ROI Version):
      - MJPEG Reader
      - Resize + Rotation
      - ROI per Polygon (statt crop top/bottom)
      - HSV -> inRange (Slider)
      - MedianBlur + Canny (Slider)
      - HoughLinesP (Slider)
      - Linienfilterung
      - VP + Winkel
      - Overlay (Polygon, Ref-Linie, VP, Lines)
      - Streams:
          /video_stream
          /filtered_stream
          /preproc_stream
    """

    def __init__(self,
                 stream_url="http://192.168.0.44:8080/?action=stream",
                 frame_width=320,
                 frame_height=240,
                 rotate_degrees=180,
                 reject_deg=4.0):

        BaseCar.__init__(self)

        self.servo_angle_filtered = None
        # Streaming
        self.stream_url = stream_url
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.rotate_degrees = rotate_degrees
        self.reject_deg = reject_deg

        # Polygon-ROI (in Bildkoordinaten)
        # Standard: horizontaler Streifen zwischen 20% und 90% Höhe, volle Breite
        self.crop_poly = [
            (int(self.frame_width*0.2), int(self.frame_height*0.2)),  # linke obere Ecke
            (int(self.frame_width*0.8), int(self.frame_height*0.2)),  # rechte obere Ecke
            (self.frame_width-1, int(self.frame_height*0.85)),         # rechte untere Ecke
            (0, int(self.frame_height*0.85))                            # linke untere Ecke
        ]

        # HSV Range (steuert cv2.inRange)
        self.hsv_lower = np.array([0, 0, 0], dtype=np.uint8)
        self.hsv_upper = np.array([179, 255, 255], dtype=np.uint8)

        # Canny parameters (Slider)
        self.canny_low = 100
        self.canny_high = 200

        # Hough parameters (Slider)
        self.hough_threshold = 20
        self.hough_minlength = 20
        self.hough_maxgap = 10

        # Pipeline state
        self.proc_frame = None
        self.proc_edges = None
        self.proc_pre = None
        self.proc_lines = []
        self.proc_vp = None
        self.proc_angle = None
        self.proc_ref = None

        # Referenzpunkt-Parameter
        self.y_ref_frac = 0.70  # 70% Höhe

        # Reader
        self.latest_frame = None
        self._stop = False

        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._processing_loop, daemon=True).start()

    # ===========================================================
    # Public Setter
    # ===========================================================
    def set_hsv_range(self, h_low, s_low, v_low, h_high, s_high, v_high):
        h_low  = max(0, min(179, int(h_low)))
        h_high = max(0, min(179, int(h_high)))
        s_low  = max(0, min(255, int(s_low)))
        s_high = max(0, min(255, int(s_high)))
        v_low  = max(0, min(255, int(v_low)))
        v_high = max(0, min(255, int(v_high)))

        hl, hh = sorted([h_low, h_high])
        sl, sh = sorted([s_low, s_high])
        vl, vh = sorted([v_low, v_high])

        self.hsv_lower = np.array([hl, sl, vl], dtype=np.uint8)
        self.hsv_upper = np.array([hh, sh, vh], dtype=np.uint8)

    def set_canny_params(self, low, high):
        self.canny_low = max(0, min(300, int(low)))
        self.canny_high = max(1, min(300, int(high)))

    def set_hough_params(self, threshold, minlength, maxgap):
        self.hough_threshold = int(threshold)
        self.hough_minlength = int(minlength)
        self.hough_maxgap = int(maxgap)

    def set_crop_polygon(self, points):
        """Setzt das Polygon als Liste von (x, y)-Tupeln in Bildkoordinaten."""
        self.crop_poly = [(int(x), int(y)) for (x, y) in points]

    # ===========================================================
    def _reader(self):
        buf = b""
        while not self._stop:
            try:
                r = requests.get(self.stream_url, stream=True, timeout=2)
                for chunk in r.iter_content(1024):
                    if not chunk:
                        continue
                    buf += chunk
                    a = buf.find(b"\xff\xd8")
                    b = buf.find(b"\xff\xd9")
                    if a != -1 and b != -1 and b > a:
                        jpg = buf[a:b+2]
                        buf = buf[b+2:]
                        img = cv2.imdecode(
                            np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
                        if img is not None:
                            self.latest_frame = img
            except:
                time.sleep(0.05)

    # ===========================================================
    def _processing_loop(self):
        while not self._stop:
            self.process()
            time.sleep(0.02)

    # ===========================================================
    def process(self):
        frame = self._prepare_frame()
        if frame is None:
            self.proc_frame = None
            self.proc_pre = None
            self.proc_edges = None
            self.proc_lines = []
            self.proc_vp = None
            self.proc_angle = None
            self.proc_ref = None
            return

        self.proc_frame = frame.copy()

        # === HSV ===
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.hsv_lower, self.hsv_upper)
        H, W = mask.shape[:2]

        # Referenzpunkt für Winkelberechnung
        self.x_ref = int(self.frame_width * 0.5)      # Mitte des Bildes
        self.y_ref = int(self.frame_height * self.y_ref_frac)
        self.proc_ref = (self.x_ref, self.y_ref)

        # --- Polygon-Maske ---
        poly_np = np.array(self.crop_poly, dtype=np.int32)
        roi_mask = np.zeros((H, W), dtype=np.uint8)
        if poly_np.ndim == 2:
            cv2.fillPoly(roi_mask, [poly_np], 255)
        else:
            # Fallback, sollte nicht eintreten
            cv2.fillPoly(roi_mask, [poly_np.reshape(-1, 2)], 255)

        # --- Preprocessing innerhalb des Polygons ---
        median_blurred = cv2.medianBlur(mask, 13)
        pre_full = cv2.bitwise_and(median_blurred, roi_mask)
        self.proc_pre = cv2.cvtColor(pre_full, cv2.COLOR_GRAY2BGR)

        # --- Canny + Masking ---
        edges_full = cv2.Canny(pre_full, self.canny_low, self.canny_high)
        edges_full = cv2.bitwise_and(edges_full, roi_mask)
        self.proc_edges = edges_full

        # --- Hough direkt in Vollbild-Koordinaten ---
        raw = cv2.HoughLinesP(
            edges_full,
            1,
            np.pi/180,
            threshold=self.hough_threshold,
            minLineLength=self.hough_minlength,
            maxLineGap=self.hough_maxgap
        )

        # Endpunkte im Polygon halten
        remapped = []
        if raw is not None:
            for L in raw:
                x1, y1, x2, y2 = L[0]
                inside1 = cv2.pointPolygonTest(poly_np, (float(x1), float(y1)), False) >= 0
                inside2 = cv2.pointPolygonTest(poly_np, (float(x2), float(y2)), False) >= 0
                if inside1 and inside2:
                    remapped.append([[x1, y1, x2, y2]])

        raw = np.array(remapped, dtype=np.int32) if remapped else None
        self.proc_lines = self._filter_lines(raw)

        # VP & Winkel
        segs = [np.array([[x1, y1], [x2, y2]]) for x1, y1, x2, y2, *_ in self.proc_lines]
        vp = self._calc_vp(segs)
        self.proc_vp = None if vp is None else vp.astype(int)
        self.proc_angle = self._calc_angle(self.proc_vp)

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
    def _filter_lines(self, raw):
        if raw is None:
            return []
        MIN_M = math.tan(math.radians(self.reject_deg))
        MAX_M = math.tan(math.radians(90 - self.reject_deg))
        out = []
        for L in raw:
            x1, y1, x2, y2 = L[0]
            dx, dy = x2 - x1, y2 - y1
            m = 1e9 if dx == 0 else dy / dx
            if not (MIN_M <= abs(m) <= MAX_M):
                continue
            length2 = dx * dx + dy * dy
            if length2 < 25 * 25:
                continue
            c = y2 - m * x2
            out.append([x1, y1, x2, y2, m, c, length2])
        out.sort(key=lambda x: x[6], reverse=True)
        return out[:10]

    # ===========================================================
    def _perp(self, a):
        return np.array([-a[1], a[0]])

    def _calc_vp(self, segs):
        if not segs:
            return None
        ints = []
        for i, s1 in enumerate(segs):
            for s2 in segs[i+1:]:
                da = s1[0] - s1[1]
                db = s2[0] - s2[1]
                dp = s1[0] - s2[0]
                dap = self._perp(da)
                denom = np.dot(dap, db)
                if denom == 0:
                    continue
                pt = (np.dot(dap, dp) / denom) * db + s2[0]
                ints.append(pt)
        return None if not ints else np.median(np.array(ints), axis=0)

    # ===========================================================
    def _calc_angle(self, vp):
        if vp is None:
            self.drive(angle=None, speed=0)
            return None

        dx = vp[0] - self.x_ref
        dy = max(1.0, abs(vp[1] - self.y_ref))
        angle_deg = math.degrees(math.atan2(dx, dy))

        servo_angle_raw = int(90 + angle_deg)
        servo_angle_raw = max(45, min(135, servo_angle_raw))

        # --- FILTER ---
        alpha = 0.25  # Glättungsfaktor einstellen
        if self.servo_angle_filtered is None:
            self.servo_angle_filtered = servo_angle_raw
        else:
            self.servo_angle_filtered = (
                alpha * servo_angle_raw +
                (1 - alpha) * self.servo_angle_filtered
            )

        servo_angle = int(self.servo_angle_filtered)

        # Auto-drive
        self.drive(angle=servo_angle, speed=10)

        return angle_deg

    # ===========================================================
    # Overlay
    # ===========================================================
    def _draw_overlay(self, base_img):
        if len(base_img.shape) == 2:
            out = cv2.cvtColor(base_img, cv2.COLOR_GRAY2BGR)
        else:
            out = base_img.copy()

        # Referenzkreuz
        if self.proc_ref is not None:
            mid_x, mid_y = self.proc_ref
            cv2.line(out, (mid_x - 10, mid_y), (mid_x + 10, mid_y), (0, 255, 0), 2, cv2.LINE_AA)
            cv2.line(out, (mid_x, mid_y - 10), (mid_x, mid_y + 10), (0, 255, 0), 2, cv2.LINE_AA)

        H, W = out.shape[:2]

        # Polygon-Overlay
        if getattr(self, "crop_poly", None):
            pts = np.array(self.crop_poly, dtype=np.int32).reshape((-1, 1, 2))
            cv2.polylines(out, [pts], isClosed=True, color=(255, 255, 255), thickness=2)
            x0, y0 = self.crop_poly[0]
            cv2.putText(out, "ROI polygon", (min(max(0, x0+6), W-100), max(12, y0-6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        # Referenzlinie
        y_ref = getattr(self, 'y_ref', int(H * self.y_ref_frac))
        cv2.line(out, (0, y_ref), (W - 1, y_ref), (0, 200, 255), 1)
        cv2.putText(out, "ref", (6, max(10, y_ref - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 200, 255), 1)

        # Gefundene Linien
        for (x1, y1, x2, y2, *_) in (self.proc_lines or []):
            cv2.line(out, (x1, y1), (x2, y2), (0, 255, 255), 3)

        # VP & Textbox
        vp_txt = "VP: -"
        if self.proc_vp is not None:
            cx, cy = int(self.proc_vp[0]), int(self.proc_vp[1])
            cv2.circle(out, (cx, cy), 5, (255, 0, 255), -1)
            vp_txt = f"VP: ({cx},{cy})"

        angle_txt = "Angle: -"
        if self.proc_angle is not None:
            angle_txt = f"Angle: {self.proc_angle:.2f} deg"
        lines_txt = f"Lines: {len(self.proc_lines or [])}"

        pad = 6
        line_h = 18
        x = 6
        y_base = H - 6

        box_w = max(len(s) for s in (vp_txt, angle_txt, lines_txt)) * 9 + pad * 2
        box_h = line_h * 3 + pad * 2

        overlay = out.copy()
        cv2.rectangle(overlay, (x, y_base - box_h), (x + box_w, y_base), (0, 0, 0), -1)
        out[y_base - box_h:y_base, x:x + box_w] = cv2.addWeighted(
            overlay[y_base - box_h:y_base, x:x + box_w],
            0.55,
            out[y_base - box_h:y_base, x:x + box_w],
            0.45, 0
        )

        cv2.putText(out, vp_txt, (x + pad, y_base - pad - line_h * 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(out, angle_txt, (x + pad, y_base - pad - line_h),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(out, lines_txt, (x + pad, y_base - pad),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        return out

    def get_raw_frame(self):
        return self.proc_frame

    def get_status(self):
        return {
            "ref": None if self.proc_ref is None else [int(self.proc_ref[0]), int(self.proc_ref[1])],
            "vp": None if self.proc_vp is None else [int(self.proc_vp[0]), int(self.proc_vp[1])],
            "angle": self.proc_angle,
            "lines": [
                {"x1": int(x1), "y1": int(y1), "x2": int(x2), "y2": int(y2)}
                for (x1, y1, x2, y2, *_) in (self.proc_lines or [])
            ],
            "lines_count": len(self.proc_lines)
        }

    def stop(self):
        self._stop = True

    # ===========================================================
    # Streams
    # ===========================================================
    def generate_rotated_stream(self):
        while True:
            if self.proc_frame is None:
                time.sleep(0.02); continue
            ok, jpeg = cv2.imencode(".jpg", self.proc_frame)
            if ok:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg.tobytes() + b"\r\n\r\n"

    def generate_filtered_stream(self):
        while True:
            if self.proc_edges is None:
                time.sleep(0.02); continue
            vis = self._draw_overlay(self.proc_edges)
            ok, jpeg = cv2.imencode(".jpg", vis)
            if ok:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg.tobytes() + b"\r\n\r\n"

    def generate_preproc_stream(self):
        while True:
            if self.proc_pre is None:
                time.sleep(0.02); continue
            ok, jpeg = cv2.imencode(".jpg", self.proc_pre)
            if ok:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg.tobytes() + b"\r\n\r\n"