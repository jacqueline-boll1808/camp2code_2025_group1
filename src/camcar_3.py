# src/camcar_4.py

import threading
import time
import requests
import cv2
import numpy as np
import math

from src.basecar import BaseCar


class CamCar(BaseCar):
    """
    Vision + Autosteering + Manual override + Polygon ROI
    """

    def __init__(
        self,
        stream_url="http://192.168.0.44:8080/?action=stream",
        frame_width=320,
        frame_height=240,
        rotate_degrees=180,
    ):
        BaseCar.__init__(self)

        self.stream_url = stream_url
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.rotate_degrees = rotate_degrees

        # ---- MANUAL OVERRIDE ----
        self.manual_override = False
        self.manual_angle = 90
        self.manual_speed = 0

        # ---- Steering reference ----
        self.x_ref = int(frame_width * 0.5)
        self.y_ref_frac = 0.70
        self.y_ref = int(frame_height * self.y_ref_frac)

        # ---- Polygonales ROI (Trapez) ----
        self.roi_polygon = np.array([
            [int(self.frame_width*0.15), int(self.frame_height*0.3)],
            [int(self.frame_width*0.85), int(self.frame_height*0.3)],
            [self.frame_width-1,         self.frame_height-20],
            [0,                          self.frame_height-20]
        ], dtype=np.int32)

        # Visualization helpers
        self.last_y_ref = self.y_ref

        # Filter für Servo
        self.servo_angle_filtered = None

        # Vision Thresholds
        self.hsv_lower = np.array([0,0,0], dtype=np.uint8)
        self.hsv_upper = np.array([179,255,70], dtype=np.uint8)

        self.canny_low = 100
        self.canny_high = 200

        self.hough_threshold = 20
        self.hough_minlength = 20
        self.hough_maxgap = 10

        # Pipeline states
        self.latest_frame = None
        self.proc_frame = None
        self.proc_edges = None
        self.proc_pre = None
        self.proc_lines = []
        self.proc_vp = None
        self.proc_angle = None
        self.proc_frame_id = 0

        # Thread control
        self._stop = False

        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._processing_loop, daemon=True).start()


    # =====================================================================
    # READER
    # =====================================================================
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
                        img = cv2.imdecode(np.frombuffer(jpg, np.uint8),
                                           cv2.IMREAD_COLOR)
                        if img is not None:
                            self.latest_frame = img
            except:
                time.sleep(0.05)


    # =====================================================================
    # PROCESS LOOP
    # =====================================================================
    def _processing_loop(self):
        while not self._stop:
            self.process()
            time.sleep(0.02)


    # =====================================================================
    # PROCESS()
    # =====================================================================
    def process(self):
        frame = self._prepare_frame()
        if frame is None:
            return

        self.proc_frame = frame.copy()

        H, W = frame.shape[:2]

        # dynamisch y_ref aktualisieren
        self.y_ref = int(self.y_ref_frac * H)
        self.last_y_ref = self.y_ref

        # -------------------------------------------------------------
        # POLYGON-MASKE (ROI)
        # -------------------------------------------------------------
        mask_poly = np.zeros((H, W), dtype=np.uint8)
        cv2.fillPoly(mask_poly, [self.roi_polygon], 255)

        # frame maskieren
        frame_roi = cv2.bitwise_and(frame, frame, mask=mask_poly)

        # HSV & Maske
        hsv = cv2.cvtColor(frame_roi, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.hsv_lower, self.hsv_upper)

        # median blur
        med = cv2.medianBlur(mask, 13)

        # preproc image speichern
        self.proc_pre = cv2.cvtColor(med, cv2.COLOR_GRAY2BGR)

        # Canny
        edges = cv2.Canny(med, self.canny_low, self.canny_high)

        # edges ebenfalls polys maskieren
        edges = cv2.bitwise_and(edges, edges, mask=mask_poly)
        self.proc_edges = edges

        # -------------------------------------------------------------
        # HOUGH
        # -------------------------------------------------------------
        raw = cv2.HoughLinesP(
            edges, 1, np.pi/180,
            threshold=self.hough_threshold,
            minLineLength=self.hough_minlength,
            maxLineGap=self.hough_maxgap
        )

        if raw is None:
            self.proc_lines = []
            return

        # shape: (N,1,4) -> (N,4)
        lines = raw.reshape(-1, 4)

        # ---- ROI Grenzen nur EINMAL berechnen ----
        xmin = self.roi_polygon[:, 0].min()
        xmax = self.roi_polygon[:, 0].max()
        margin = 40

        left_limit  = xmin + margin
        right_limit = xmax - margin

        # ---- Polygon-Randlinien entfernen (vektorisiert) ----
        x1 = lines[:, 0]
        x2 = lines[:, 2]

        mask_not_left  = ~((x1 < left_limit)  & (x2 < left_limit))
        mask_not_right = ~((x1 > right_limit) & (x2 > right_limit))

        mask_roi = mask_not_left & mask_not_right

        lines = lines[mask_roi]

        dx = lines[:, 2] - lines[:, 0]
        dy = lines[:, 3] - lines[:, 1]

        # Toleranz (z.B. 10°)
        angle_tol = np.deg2rad(3)
        tan_tol = np.tan(angle_tol)

        # Horizontal: |dy/dx| klein
        mask_horizontal = np.abs(dy) <= np.abs(dx) * tan_tol

        # Vertikal: |dx/dy| klein
        mask_vertical = np.abs(dx) <= np.abs(dy) * tan_tol

        # je nachdem was du willst:
        mask_hv = mask_horizontal | mask_vertical
        self.proc_lines = lines[~mask_hv].tolist()
        # -------------------------------------------------------------
        # VP
        # -------------------------------------------------------------
        vp = self._calc_vp(self.proc_lines)
        self.proc_vp = None if vp is None else vp

        # -------------------------------------------------------------
        # ANGLE
        # -------------------------------------------------------------
        self.proc_angle = self._calc_angle(self.proc_vp)

        self.proc_frame_id += 1


    # =====================================================================
    # PREPARE FRAME
    # =====================================================================
    def _prepare_frame(self):
        if self.latest_frame is None:
            return None
        img = cv2.resize(self.latest_frame,
                         (self.frame_width, self.frame_height))
        if self.rotate_degrees == 180:
            img = cv2.rotate(img, cv2.ROTATE_180)
        return img


    # =====================================================================
    # CALC VP
    # =====================================================================
    def _calc_vp(self, lines):
        if not lines:
            return None

        ints = []
        for i,(x1,y1,x2,y2) in enumerate(lines):
            p1 = np.array([x1,y1])
            p2 = np.array([x2,y2])
            da = p1 - p2

            for (x3,y3,x4,y4) in lines[i+1:]:
                p3 = np.array([x3,y3])
                p4 = np.array([x4,y4])
                db = p3 - p4
                dp = p1 - p3

                dap = np.array([-da[1], da[0]])
                denom = np.dot(dap, db)
                if denom == 0:
                    continue

                pt = (np.dot(dap, dp) / denom) * db + p3
                ints.append(pt)

        if not ints:
            return None

        return np.median(np.array(ints), axis=0).astype(int)


    # =====================================================================
    # CALC ANGLE (always calculate, only drive when auto)
    # =====================================================================
    def _calc_angle(self, vp):

        if vp is None:
            self.proc_angle = None
            if not self.manual_override:
                self.drive(angle=None, speed=0)
            return None

        dx = vp[0] - self.x_ref
        dy = max(1.0, abs(vp[1] - self.y_ref))

        angle_deg = math.degrees(math.atan2(dx, dy))
        self.proc_angle = angle_deg

        servo_raw = int(90 + angle_deg)
        servo_raw = max(45, min(135, servo_raw))

        alpha = 0.3
        if self.servo_angle_filtered is None:
            self.servo_angle_filtered = servo_raw
        else:
            self.servo_angle_filtered = \
                alpha*servo_raw + (1-alpha)*self.servo_angle_filtered

        servo_angle = int(self.servo_angle_filtered)

        if not self.manual_override:
            self.drive(angle=servo_angle, speed=10)

        return angle_deg


    # =====================================================================
    # OVERLAY
    # =====================================================================
    def _draw_overlay(self, base):
        if base is None:
            return None

        if len(base.shape)==2:
            out = cv2.cvtColor(base, cv2.COLOR_GRAY2BGR)
        else:
            out = base.copy()

        H, W = out.shape[:2]

        # Polygon ROI
        cv2.polylines(out, [self.roi_polygon], True, (255,255,255), 2)

        # Ref cross
        cv2.line(out,
                 (self.x_ref-10, self.y_ref),
                 (self.x_ref+10, self.y_ref),
                 (0,255,0),2)

        cv2.line(out,
                 (self.x_ref, self.y_ref-10),
                 (self.x_ref, self.y_ref+10),
                 (0,255,0),2)

        # Lines
        for x1,y1,x2,y2 in self.proc_lines:
            cv2.line(out,(x1,y1),(x2,y2),(0,255,255),2)

        # VP
        vp_txt = "VP: -"
        if self.proc_vp is not None:
            cx,cy = int(self.proc_vp[0]), int(self.proc_vp[1])
            cv2.circle(out,(cx,cy),5,(255,0,255),-1)
            vp_txt = f"VP:({cx},{cy})"

        # Textbox
        angle_txt = "Angle: -"
        if self.proc_angle is not None:
            angle_txt = f"Angle: {self.proc_angle:.2f}"

        lines_txt = f"Lines: {len(self.proc_lines)}"

        pad = 6
        lh = 18
        x = 6
        y_base = H-6

        box_w = max(len(vp_txt),len(angle_txt),len(lines_txt))*9 + pad*2
        box_h = lh*3 + pad*2

        overlay = out.copy()
        cv2.rectangle(overlay,(x,y_base-box_h),(x+box_w,y_base),(0,0,0),-1)
        out[y_base-box_h:y_base, x:x+box_w] = cv2.addWeighted(
            overlay[y_base-box_h:y_base, x:x+box_w], 0.55,
            out[y_base-box_h:y_base, x:x+box_w],     0.45,
            0
        )

        cv2.putText(out, vp_txt,
                    (x+pad, y_base-pad-lh*2),
                    cv2.FONT_HERSHEY_SIMPLEX,0.5,
                    (255,255,255),1)

        cv2.putText(out, angle_txt,
                    (x+pad, y_base-pad-lh),
                    cv2.FONT_HERSHEY_SIMPLEX,0.5,
                    (255,255,255),1)

        cv2.putText(out, lines_txt,
                    (x+pad, y_base-pad),
                    cv2.FONT_HERSHEY_SIMPLEX,0.5,
                    (255,255,255),1)

        return out


    # =====================================================================
    # STREAM OUTPUTS
    # =====================================================================
    def generate_rotated_stream(self):
        while True:
            if self.proc_frame is None:
                time.sleep(0.02); continue
            ok,jpg = cv2.imencode(".jpg", self.proc_frame)
            if ok:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
                       + jpg.tobytes() + b"\r\n\r\n")

    def generate_filtered_stream(self):
        while True:
            if self.proc_edges is None:
                time.sleep(0.02); continue
            vis = self._draw_overlay(self.proc_edges)
            ok,jpg = cv2.imencode(".jpg", vis)
            if ok:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
                       + jpg.tobytes() + b"\r\n\r\n")

    def generate_preproc_stream(self):
        while True:
            if self.proc_pre is None:
                time.sleep(0.02); continue
            ok,jpg = cv2.imencode(".jpg", self.proc_pre)
            if ok:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
                       + jpg.tobytes() + b"\r\n\r\n")


    # =====================================================================
    # STATUS
    # =====================================================================
    def get_status(self):
        return {
            "vp": None if self.proc_vp is None
                  else [int(self.proc_vp[0]), int(self.proc_vp[1])],
            "angle": self.proc_angle,
            "frame_id": self.proc_frame_id,
            "manual_override": self.manual_override
        }


    def stop(self):
        self._stop = True