from src.camcar import *
from helpers.basisklassen_cam import Camera
import cv2
import numpy as np
import pandas as pd


class OpenCVCar(CamCar):

    def __init__(
        self,
        turning_offset=0,
        forward_A=0,
        forward_B=0,
        steering_angle=90,
        speed=0,
        cam=None,
        # min_area = 80,
        # min_length = 40,
        # lower_hue = lower_hue,
        # upper_hue = upper_hue
        ):
        
        super().__init__(turning_offset, forward_A, forward_B, steering_angle, speed)
        self.cam = cam if cam else Camera()
        self.calculated_steering_angle = 90
        self.road_width = None 
        self.min_area = 90
        self.min_length = 40
        self.max_ratio = 0.5
        self.lower_hue = 80
        self.upper_hue = 140
        self.lower_blue = (80, 80, 50)
        self.upper_blue = (140, 255, 255)
        self.last_road_center = None
        self.last_steering_angle = 90


    def stream_processed(self):
        while True:
            frame = self.cam.get_frame()
            if frame is None:
                continue

            steering_angle, road_center = self.generate_angle(frame)

            #  HSV-Bild erzeugen
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            lower_blue = self.lower_blue
            upper_blue = self.upper_blue
            mask = cv2.inRange(hsv, lower_blue, upper_blue)

            kernel = np.ones((5, 5), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)


            # Konturen 
            contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )

            mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)

            for cnt in contours:
                area = cv2.contourArea(cnt)
                rect = cv2.minAreaRect(cnt)
                length = max(rect[1])
                w,h = rect[1]
                ratio = min(w,h)/max(w,h)
                cx = int(rect[0][0])
                
                # Kleine Störungen rot makieren
                if area < self.min_area or length < self.min_length or ratio > self.max_ratio:
                    box = cv2.boxPoints(rect)
                    box = np.int0(box)
                    cv2.drawContours(mask_bgr, [box], 0, (0, 0, 255), 2)  # Rot
                    continue

                # Große Objekte grün markieren
                box = cv2.boxPoints(rect)
                box = np.int0(box)
                if cx < road_center:
                    cv2.drawContours(mask_bgr, [box], 0, (255, 0, 0), 2)
                else:
                    cv2.drawContours(mask_bgr, [box], 0, (0, 255, 0), 2)


            # Overlay
            overlay = cv2.addWeighted(frame, 0.7, mask_bgr, 0.3, 0)

            h, w = overlay.shape[:2]
            image_center = w // 2

            # Straßenmitte
            if road_center is not None:
                cv2.line(
                    overlay,
                    (road_center, h),
                    (road_center, int(h * 0.6)),
                    (0, 255, 255),
                    3
                )

            # Lenkwinkel-Pfeil
            arrow_length = 120
            angle_rad = np.deg2rad(steering_angle - 90)

            start_point = (image_center, h - 20)
            end_point = (
                int(image_center + arrow_length * np.sin(angle_rad)),
                int(h - 20 - arrow_length * np.cos(angle_rad))
            )

            cv2.arrowedLine(
                overlay,
                start_point,
                end_point,
                (0, 0, 255),
                4,
                tipLength=0.3
            )

            # Text
            cv2.putText(
                overlay,
                f"Lenkwinkel: {steering_angle} {road_center}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 255),
                2
            )

            _, jpeg = cv2.imencode(".jpg", overlay)
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + jpeg.tobytes()
                + b"\r\n"
            )

    def generate_angle(self, frame):
        import numpy as np
        import cv2

        # -----------------------------
        # Initialisierung
        # -----------------------------
        if not hasattr(self, "last_steering_angle"):
            self.last_steering_angle = 90
        if not hasattr(self, "last_road_center"):
            self.last_road_center = frame.shape[1] // 2
        if not hasattr(self, "last_line_angle"):
            self.last_line_angle = 0
        if not hasattr(self, "integral"):
            self.integral = 0
        if not hasattr(self, "last_error"):
            self.last_error = 0

        h, w, _ = frame.shape
        image_center = w // 2

        # -----------------------------
        # HSV + Maske
        # -----------------------------
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.lower_blue, self.upper_blue)

        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        # -----------------------------
        # Konturen finden
        # -----------------------------
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        centers = []
        points = []

        for cnt in contours:
            if cv2.contourArea(cnt) < self.min_area:
                continue
            rect = cv2.minAreaRect(cnt)
            rw, rh = rect[1]
            if rw == 0 or rh == 0 or max(rw, rh) < self.min_length:
                continue
            cx = int(rect[0][0])
            centers.append(cx)
            points.extend([tuple(p[0]) for p in cnt])

        # -----------------------------
        # FALL 0: KEINE LINIE
        # -----------------------------
        if len(points) < 2:
            steering_angle = int(self.last_steering_angle + (self.last_steering_angle - 90) * 0.3)
            steering_angle = int(np.clip(steering_angle, 30, 150))
            self.last_steering_angle = steering_angle
            return steering_angle, self.last_road_center

        # -----------------------------
        # Polynom-Fit
        # -----------------------------
        x = np.array([p[0] for p in points])
        y = np.array([p[1] for p in points])
        poly = np.polyfit(y, x, 2)

        y_ref = int(max(y) * 0.3)
        x_ref = np.polyval(poly, y_ref)

        # -----------------------------
        # Center-Fehler (Vorzeichen angepasst)
        # -----------------------------
        center_error = x_ref - image_center  # rechts = positiv, links = negativ

        # -----------------------------
        # Krümmung der Linie
        # -----------------------------
        a, b = poly[0], poly[1]
        curvature = 2 * a * y_ref + b

        # -----------------------------
        # PID-Regler (Vorzeichen korrigiert)
        # -----------------------------
        kp, ki, kd = 0.8, 0.0, 0.2
        error = np.degrees(curvature) + 0.05 * center_error  # jetzt korrekt: rechts > 0, links < 0
        self.integral += error
        derivative = error - self.last_error
        self.last_error = error
        steering_offset = kp * error + ki * self.integral + kd * derivative

        steering_angle = 90 + steering_offset
        steering_angle = int(np.clip(steering_angle, 30, 150))

        # -----------------------------
        # Update letzte Werte
        # -----------------------------
        self.last_steering_angle = steering_angle
        self.last_line_angle = 0
        self.last_road_center = int(np.mean(centers)) if centers else image_center

        return steering_angle, self.last_road_center

    # def generate_angle(self, frame):
    #     # -----------------------------
    #     # Initialisierung
    #     # -----------------------------
    #     if not hasattr(self, "last_steering_angle"):
    #         self.last_steering_angle = 90
    #     if not hasattr(self, "last_road_center"):
    #         self.last_road_center = frame.shape[1] // 2
    #     if not hasattr(self, "last_line_angle"):
    #         self.last_line_angle = 0

    #     h, w, _ = frame.shape
    #     image_center = w // 2

    #     # -----------------------------
    #     # HSV + Maske
    #     # -----------------------------
    #     hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    #     mask = cv2.inRange(hsv, self.lower_blue, self.upper_blue)

    #     kernel = np.ones((5, 5), np.uint8)
    #     mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    #     mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    #     # -----------------------------
    #     # Konturen finden
    #     # -----------------------------
    #     contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    #     centers = []
    #     angles = []

    #     for cnt in contours:
    #         if cv2.contourArea(cnt) < self.min_area:
    #             continue
    #         rect = cv2.minAreaRect(cnt)
    #         rw, rh = rect[1]
    #         if rw == 0 or rh == 0:
    #             continue
    #         length = max(rw, rh)
    #         if length < self.min_length:
    #             continue
    #         cx = int(rect[0][0])
    #         centers.append(cx)
    #         vx, vy, _, _ = cv2.fitLine(cnt, cv2.DIST_L2, 0, 0.01, 0.01)
    #         angle = np.arctan2(vy, vx)
    #         angles.append(angle)

    #     # -----------------------------
    #     # FALL 0: KEINE LINIE
    #     # -----------------------------
    #     if len(angles) == 0:
    #         # letzter Lenkwinkel leicht verstärken, um Linie wiederzufinden
    #         steering_angle = int(self.last_steering_angle + (self.last_steering_angle - 90) * 0.3)
    #         steering_angle = int(np.clip(steering_angle, 30, 150))
    #         self.last_steering_angle = steering_angle
    #         return steering_angle, self.last_road_center

    #     # -----------------------------
    #     # Linienwinkel in Grad
    #     # -----------------------------
    #     angles_deg = [90 - np.degrees(a) for a in angles]

    #     # -----------------------------
    #     # FALL 1: NUR EINE LINIE
    #     # -----------------------------
    #     if len(angles) == 1:
    #         line_pos = centers[0]
    #         angle_deg = angles_deg[0]
    #         center_error = line_pos - image_center

    #         # Kurvenverstärkung für fast waagrechte Linie
    #         if abs(angle_deg) < 10:
    #             curve_boost = 4 + 0.05 * abs(center_error)
    #         else:
    #             curve_boost = 2 + 0.03 * abs(center_error)

    #         if center_error > 0:
    #             # Linie rechts → Auto nach links
    #             steering_angle = 90 - angle_deg * curve_boost - 0.1 * center_error
    #         else:
    #             # Linie links → Auto nach rechts
    #             steering_angle = 90 + angle_deg * curve_boost - 0.1 * center_error

    #         steering_angle = int(np.clip(steering_angle, 30, 150))

    #         self.last_steering_angle = steering_angle
    #         self.last_line_angle = angle_deg
    #         self.last_road_center = line_pos
    #         return steering_angle, line_pos

    #     # -----------------------------
    #     # FALL 2: ZWEI ODER MEHR LINIEN
    #     # -----------------------------
    #     road_center = int(np.mean(centers))
    #     self.last_road_center = road_center
    #     center_error = road_center - image_center
    #     mean_angle = np.mean(angles_deg)

    #     # Lenkwinkel = mittlere Linienrichtung + Positionskorrektur, 90° = geradeaus
    #     steering_angle = 90 + mean_angle - 0.05 * center_error
    #     steering_angle = int(np.clip(steering_angle, 30, 150))

    #     self.last_steering_angle = steering_angle
    #     self.last_line_angle = mean_angle
    #     return steering_angle, road_center

    # def generate_angle(self, frame):
    #     # --- HSV-Maske ---
    #     hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    #     lower_blue = self.lower_blue
    #     upper_blue = self.upper_blue
    #     mask = cv2.inRange(hsv, lower_blue, upper_blue)

    #     kernel = np.ones((5, 5), np.uint8)
    #     mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    #     mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    #     h, w = mask.shape
    #     center_x = w // 2

    #     # Nur unterer Teil des Bildes nutzen
    #     #half_h = h // 3 **2
    #     #mask = mask[half_h:, :]

    #     # --- Konturen ---
    #     contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    #     left_x = []
    #     right_x = []
    #     angles = []

    #     for cnt in contours:
    #         if cv2.contourArea(cnt) < self.min_area:
    #             continue

    #         rect = cv2.minAreaRect(cnt)
    #         rw, rh = rect[1]

    #         if rw == 0 or rh == 0:
    #             continue

    #         length = max(rw, rh)
    #         if length < self.min_length:
    #             continue

    #         # Verhältnis prüfen (fast quadratische Objekte ignorieren)
    #         ratio = min(rw, rh) / max(rw, rh)
    #         if ratio > self.max_ratio:
    #             continue

    #         # Klassifizierung links/rechts
    #         cx = int(rect[0][0])
    #         if cx < center_x:
    #             left_x.append(cx)
    #         else:
    #             right_x.append(cx)

    #         # Linienwinkel berechnen
    #         [vx, vy, x0, y0] = cv2.fitLine(cnt, cv2.DIST_L2, 0, 0.01, 0.01)
    #         angle_deg = np.rad2deg(np.arctan2(vx, vy))
    #         angles.append(angle_deg)

    #     road_center = None
    #     # Straßenbreite lernen
    #     if left_x and right_x:
    #         self.road_width = int(np.mean(right_x) - np.mean(left_x))
    #         road_center = (int(np.mean(left_x)) + int(np.mean(right_x))) // 2
    #         self.last_road_center = road_center

    #     # Falls nur eine Seite erkannt
    #     if not left_x and right_x and self.road_width:
    #         left_x.append(int(np.mean(right_x) - self.road_width))
    #         road_center = self.last_road_center

    #     if not right_x and left_x and self.road_width:
    #         right_x.append(int(np.mean(left_x) + self.road_width))
    #         road_center = self.last_road_center

    #     # Straßenmitte
    #     if not left_x and not right_x:
    #         road_center = center_x
        
    #     if road_center is None:
    #         road_center = center_x
        
    #     #else:
    #     #    road_center = (int(np.mean(left_x)) + int(np.mean(right_x))) // 2
    #     #    self.last_road_center = road_center

    #     # Lenkwinkel berechnen
    #     center_error = road_center - center_x

    #     # Linienwinkelmittelwert
    #     angle_error = 0
    #     if angles:
    #         mean_angle = np.mean(angles)
    #         angle_error = mean_angle - 90  # 90° = gerade Linie

    #     # Gewichtung der Korrektur
    #     k_center = 0.10
    #     k_angle = 0.5

    #     steering_angle = int(90 + center_error * k_center + angle_error * k_angle)
    #     steering_angle = max(45, min(135, steering_angle))

    #     self.calculated_steering_angle = steering_angle
    #     return steering_angle, road_center

    def drive_mode_8(self) -> None:
        """
        Fahrmodus 8 - Fahren in blauen Linien: durchgehend, bis STOP gedrückt.
        """
        print("-> drive_mode_8() called")

        self.stop_requested = False  # Flag für Stop

        while not self.should_stop():
            frame = self.cam.get_frame()  # Bild von der Kamera holen
            if frame is None:
                continue  # Warten, bis Kamera liefert

            # Lenkwinkel und Mitte der Straße
            steering_angle, road_center = self.generate_angle(frame)

            # Auto fahren
            self.drive(steering_angle, 30)

            # Kurze Pause, damit Schleife nicht die CPU frisst
            self.safe_sleep(0.05)

        # Stop aufrufen, wenn Stop-Flag gesetzt
        self.stop(True)
        print("-> drive_mode_8() gestoppt")