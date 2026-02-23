# CamCar.py

import threading
import time
import requests
import cv2
import numpy as np
import math

from src.basecar import BaseCar


class CamCar(BaseCar):
    """
    Kamera- und Vanishing-Point-Car.
    Liest MJPEG-Stream, berechnet Linien, Vanishing-Point und Lenkwinkel.
    """

    def __init__(self, 
                 stream_url,
                 frame_width=320,
                 frame_height=240,
                 rotate_degrees=180,
                 reject_deg=4.0):

        super().__init__()

        self.stream_url = stream_url
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.rotate_degrees = rotate_degrees
        self.reject_deg = reject_deg

        # Mittelpunkt für Winkelberechnung
        self.mid_x = int(frame_width * 0.5)
        self.mid_y = int(frame_height * 0.7)
        if rotate_degrees == 180:
            self.mid_x = frame_width - self.mid_x
            self.mid_y = frame_height - self.mid_y

        # MJPEG-Reader
        self.latest_frame = None
        self._stop_flag = False

        t = threading.Thread(target=self._reader_thread, daemon=True)
        t.start()


    # =======================================================
    # PERSISTENTER MJPEG-READER
    # =======================================================
    def _reader_thread(self):
        """Liest den MJPEG-Stream kontinuierlich."""
        while not self._stop_flag:
            try:
                r = requests.get(self.stream_url, stream=True, timeout=2)
                bytes_buf = b''

                for chunk in r.iter_content(chunk_size=1024):
                    if self._stop_flag:
                        break
                    if not chunk:
                        continue

                    bytes_buf += chunk

                    a = bytes_buf.find(b'\xff\xd8')  # Start of JPEG
                    b = bytes_buf.find(b'\xff\xd9')  # End of JPEG

                    if a != -1 and b != -1 and b > a:
                        jpg = bytes_buf[a:b+2]
                        bytes_buf = bytes_buf[b+2:]

                        img = cv2.imdecode(
                            np.frombuffer(jpg, dtype=np.uint8),
                            cv2.IMREAD_COLOR
                        )
                        if img is not None:
                            self.latest_frame = img

            except Exception:
                time.sleep(0.2)


    def get_frame(self):
        """Gibt das aktuellste MJPEG-Frame zurück (BGR)."""
        if self.latest_frame is None:
            return None

        img = self.latest_frame.copy()

        # Normalisierung der Größe
        img = cv2.resize(img, (self.frame_width, self.frame_height))

        # Rotation wie in deinem Live-Code
        if self.rotate_degrees == 90:
            img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        elif self.rotate_degrees == 180:
            img = cv2.rotate(img, cv2.ROTATE_180)
        elif self.rotate_degrees == 270:
            img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)

        return img


    # =======================================================
    # LINIEN-ERKENNUNG
    # =======================================================
    def _filter_lines(self, lines):
        """Filter aus deinem Code — waagrechte Linien raus, kurze raus."""
        if lines is None:
            return []

        Final = []
        REJ = self.reject_deg

        min_m = math.tan(math.radians(REJ))
        max_m = math.tan(math.radians(90 - REJ))

        for L in lines:
            x1, y1, x2, y2 = L[0]
            dx = x2 - x1
            dy = y2 - y1

            if dx == 0:
                m = 1e9
            else:
                m = dy / dx

            if not (min_m <= abs(m) <= max_m):
                continue

            length2 = dx*dx + dy*dy
            if length2 < 25*25:
                continue

            c = y2 - m * x2
            Final.append([x1, y1, x2, y2, m, c, length2])

        Final.sort(key=lambda x: x[6], reverse=True)
        return Final[:10]


    def get_lines(self):
        """
        Gibt erkannte Linien zurück (kurze Hough-Segmente, bereits gefiltert).
        """
        frame = self.get_frame()
        if frame is None:
            return []

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blur = cv2.blur(gray, (3,3))
        edges = cv2.Canny(blur, 50, 150)

        raw = cv2.HoughLinesP(
            edges, 1, np.pi/180,
            threshold=30,
            minLineLength=25,
            maxLineGap=20
        )

        return self._filter_lines(raw)


    # =======================================================
    # VANISHING POINT
    # =======================================================
    @staticmethod
    def _perp(a):
        return np.array([-a[1], a[0]])

    @staticmethod
    def _seg_intersect(s1, s2):
        da = s1[0] - s1[1]
        db = s2[0] - s2[1]
        dp = s1[0] - s2[0]
        dap = CamCar._perp(da)
        denom = np.dot(dap, db)
        if denom == 0:
            return np.array([np.nan, np.nan])
        num = np.dot(dap, dp)
        return (num/denom) * db + s2[0]

    def get_vp(self, method="median"):
        """
        Berechnet den Vanishing-Point aus den Liniensegmenten.
        """
        lines = self.get_lines()
        if not lines:
            return None

        segments = [
            np.array([[x1, y1], [x2, y2]])
            for x1, y1, x2, y2, *_ in lines
        ]

        intersections = []
        for i, s1 in enumerate(segments):
            for j, s2 in enumerate(segments[i+1:], start=i+1):
                pt = self._seg_intersect(s1, s2)
                if not np.isnan(pt).any():
                    intersections.append(pt)

        if not intersections:
            return None

        pts = np.array(intersections)
        if method == "mean":
            vp = np.mean(pts, axis=0)
        else:
            vp = np.median(pts, axis=0)

        return vp.astype(int)


    # =======================================================
    # LENKWINKEL
    # =======================================================
    def get_angle(self):
        """Berechnet den Lenk-Winkel auf Basis des Vanishing-Points."""
        vp = self.get_vp()
        if vp is None:
            return None

        dx_raw = vp[0] - self.mid_x
        dy = max(1.0, abs(vp[1] - self.mid_y))

        sign = 1 if dx_raw >= 0 else -1
        angle = sign * math.degrees(math.atan2(abs(dx_raw), dy))
        return angle


    # =======================================================
    # Stoppen / Aufräumen
    # =======================================================
    def stop(self):
        """Beendet den MJPEG-Thread."""
        self._stop_flag = True