# src/camcar_3.py
import threading
import time
import requests
import cv2
import numpy as np
import math
from src.basecar import BaseCar

class CamCar(BaseCar):
    """
    CamCar v3 – inhaltlich wie camcar_2_polygon, aber mit Manual-Override.
    """

    def __init__(self,
                 stream_url="http://192.168.0.44:8080/?action=stream",
                 frame_width=320,
                 frame_height=240,
                 rotate_degrees=180,
                 reject_deg=3.0):

        BaseCar.__init__(self)

        self.servo_angle_filtered = None
        # Streaming
        self.stream_url = stream_url
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.rotate_degrees = rotate_degrees
        self.reject_deg = reject_deg

        # Polygon-ROI (wie camcar_2_polygon)
        self.crop_poly = [
            (int(self.frame_width*0.2), int(self.frame_height*0.01)),
            (int(self.frame_width*0.8), int(self.frame_height*0.01)),
            (self.frame_width-1,        int(self.frame_height*0.85)),
            (0,                         int(self.frame_height*0.85))
        ]

        # HSV
        self.hsv_lower = np.array([0, 0, 0], dtype=np.uint8)
        self.hsv_upper = np.array([179, 255, 255], dtype=np.uint8)

        # Canny / Hough
        self.canny_low = 100
        self.canny_high = 200
        self.hough_threshold = 20
        self.hough_minlength = 29
        self.hough_maxgap = 10

        # Pipeline state
        self.proc_frame = None
        self.proc_edges = None
        self.proc_pre = None
        self.proc_lines = []
        self.proc_vp = None
        self.proc_angle = None
        self.proc_ref = None
        self.side = None

        # Referenzpunkt
        self.y_ref_frac = 0.70

        # Manual override
        self.manual_override = True
        self.manual_angle = 90
        self.manual_speed = 0

        # Debug-Metriken
        self.debug_mask_ratio = None   # Anteil 1er in pre_full
        self.debug_edges_nz  = None    # Anzahl Kantenpixel

     
        # Reader
        self.latest_frame = None
        self._stop = False

        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._processing_loop, daemon=True).start()

    # -------------------- Public Setter --------------------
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
        self.crop_poly = [(int(x), int(y)) for (x, y) in points]

    import numpy as np

    def speed_factor(self, speed):
        # Geschwindigkeit in (% Motor power) oder km/h je nach deinem Setting
        # Definiere die Geschwindigkeits-Stützstellen:
        speeds = np.array([0, 20, 40, 60, 100], dtype=float)

        # und die zugehörigen Lenkfaktoren:
        factors = np.array([2.0, 2.5, 3.0, 3.0, 3.0], dtype=float)

        # clip auf gültigen Bereich
        s = max(min(float(speed), speeds[-1]), speeds[0])

        # lineare Interpolation
        return float(np.interp(s, speeds, factors))
    


    def lean_side_flag(self,
                    lines=None,
                    deadband_deg: float = 2.0,
                    sharp_threshold_deg: float = 30.0) -> int:
        """
        Liefert ein diskretes Lean-Signal relativ zur WAAGRECHTEN (x-Achse).

        Rückgabecodes (fixe Belegung):
        -1 → none            (|mean| <= deadband  oder keine Linien)
            0 → rechts          (0 < mean <  sharp_threshold)
            1 → links           (-sharp_threshold < mean < 0)
            2 → scharf rechts   (mean >= +sharp_threshold)
            3 → scharf links    (mean <= -sharp_threshold)

        Args:
            lines: Liste [x1,y1,x2,y2,m,c,length2]; default=self.proc_lines
            deadband_deg: tote Zone um 0° (z. B. 2°)
            sharp_threshold_deg: ab dieser Abweichung (z. B. 4°) gilt „scharf“
        """
        if lines is None:
            lines = getattr(self, "proc_lines", None)

        if not lines:
            self.lines_lean_deg = None
            self.lines_lean_dir = "none"
            return -1

        # gewichtete mittlere Neigung (Grad) berechnen
        # num = 0.0
        # den = 0.0
        thetas = []
        for (x1, y1, x2, y2, m, c, length2) in lines:
            dx, dy = x2 - x1, y2 - y1
            if dx == 0 and dy == 0:
                continue
            theta = math.degrees(math.atan2(-dy, dx))  #dy invertiert → Bildschirm nach “oben” = +y
            # (-180,180]
            # auf (-90,90] normalisieren (vermeidet Wrap)
            if theta > 90:
                theta -= 180
            elif theta <= -90:
                theta += 180
            thetas.append(theta)
            # Gewicht ~ Linienlänge (stabiler)
            # L = max(1.0, math.sqrt(max(1.0, float(length2))))
            # num += theta * L
            # den += L

        # if den <= 0.0:
        #     self.lines_lean_deg = None
        #     self.lines_lean_dir = "none"
        #     return -1
        
        if not thetas:
            self.lines_lean_deg = None
            return -1

        mean_lean = sum(thetas) / len(thetas)
        #mean_lean = np.median(thetas)
        self.lines_lean_deg = mean_lean


        #mean_lean = num / den  # in Grad relativ zur x-Achse
        self.lines_lean_deg = mean_lean  # fürs Overlay
        print(mean_lean)


        # Deadband gegen jitter (optional)
        if abs(mean_lean) <= deadband_deg:
            return -1

        if abs(mean_lean) >= sharp_threshold_deg:
            # leichte Kurve
            return 0 if mean_lean > 0 else 1
        else:
            # scharfe Kurve
            return 2 if mean_lean > 0 else 3


    def line_side_signal(self, lines):
        """
        lines: Liste wie [x1,y1,x2,y2,m,c,length2]
        return: "left", "right", "mixed", "none"
        """
        if not lines:
            return "none"

        x_ref = self.x_ref

        mids = [(x1 + x2) / 2 for (x1,y1,x2,y2,m,c,length2) in lines]

        all_left  = all(mx < x_ref for mx in mids)
        all_right = all(mx > x_ref for mx in mids)

        if all_left:
            return "left"
        if all_right:
            return "right"

        return "mixed"

    # -------------------- Threads --------------------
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
                        img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
                        if img is not None:
                            self.latest_frame = img
            except Exception:
                time.sleep(0.05)

    def _processing_loop(self):
        while not self._stop:
            self.process()
            time.sleep(0.02)

    # -------------------- Core --------------------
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

        # HSV & Maske
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.hsv_lower, self.hsv_upper)
        H, W = mask.shape[:2]

        # Referenzpunkt
        self.x_ref = int(self.frame_width * 0.5)
        self.y_ref = int(self.frame_height * self.y_ref_frac)
        self.proc_ref = (self.x_ref, self.y_ref)

        # Polygon-Maske
        poly_np = np.array(self.crop_poly, dtype=np.int32)
        roi_mask = np.zeros((H, W), dtype=np.uint8)
        cv2.fillPoly(roi_mask, [poly_np], 255)

        # Preproc in ROI
        median_blurred = cv2.medianBlur(mask, 13)
        pre_full = cv2.bitwise_and(median_blurred, roi_mask)
        self.proc_pre = cv2.cvtColor(pre_full, cv2.COLOR_GRAY2BGR)

        # Fallback-Logik (wenn Maske „zu offen“ ist)
        mask_ratio = float(np.count_nonzero(pre_full)) / (pre_full.size + 1e-9)
        self.debug_mask_ratio = mask_ratio

        if mask_ratio > 0.95:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            src_for_canny = cv2.bitwise_and(gray, roi_mask)
        else:
            src_for_canny = pre_full

        # Canny + ROI
        edges_full = cv2.Canny(src_for_canny, self.canny_low, self.canny_high)
        edges_full = cv2.bitwise_and(edges_full, roi_mask)
        self.proc_edges = edges_full
        self.debug_edges_nz = int(np.count_nonzero(edges_full))

        # Hough
        raw = cv2.HoughLinesP(
            edges_full, 1, np.pi/180,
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

    def _merge_by_mc(self, lines, m_thresh=0.2, c_thresh=30):
        """
        lines: Liste von [x1, y1, x2, y2, m, c, length2]
        m_thresh: Toleranz für Steigung
        c_thresh: Toleranz für Offset (y-Achsenabschnitt)
        """
        if len(lines) <= 1:
            return lines

        groups = []

        for ln in lines:
            x1, y1, x2, y2, m, c, length2 = ln

            added = False
            for g in groups:
                gm = g[0][4]  # m
                gc = g[0][5]  # c

                # beide Bedingungen müssen erfüllt sein:
                if abs(m - gm) < m_thresh and abs(c - gc) < c_thresh:
                    g.append(ln)
                    added = True
                    break

            if not added:
                groups.append([ln])

        # Jetzt pro Gruppe eine repräsentative Linie wählen
        merged = []
        for g in groups:
            # Option A (empfohlen): längste Linie der Gruppe
            best = max(g, key=lambda e: e[6])  # length2
            merged.append(best)

        return merged
    
    def _intersect_line_with_polygon(self, x1, y1, x2, y2, poly):
        """
        Gibt den Schnittpunkt der unendlichen Linie (x1,y1)-(x2,y2)
        mit dem Polygon poly zurück.
        Gibt den Schnittpunkt zurück, der "am weitesten oben" liegt (kleinstes y).
        """
        def intersect(p1, p2, p3, p4):
            # Liniensegment p1->p2 mit p3->p4 (unendlich) schneiden
            x1,y1 = p1
            x2,y2 = p2
            x3,y3 = p3
            x4,y4 = p4

            denom = (x1-x2)*(y3-y4) - (y1-y2)*(x3-x4)
            if denom == 0:
                return None

            px = ((x1*y2 - y1*x2)*(x3-x4) - (x1-x2)*(x3*y4 - y3*x4)) / denom
            py = ((x1*y2 - y1*x2)*(y3-y4) - (y1-y2)*(x3*y4 - y3*x4)) / denom
            return (px, py)

        # unendliche Linie
        p1 = (x1,y1)
        p2 = (x2,y2)

        # Schnitt mit allen Kanten
        intersections = []
        n = len(poly)
        for i in range(n):
            a = poly[i]
            b = poly[(i+1)%n]
            pt = intersect(p1,p2,a,b)
            if pt is None:
                continue
            px,py = pt

            # prüfen ob der Punkt tatsächlich auf dem ROI-Segment liegt
            if (min(a[0],b[0]) -1 <= px <= max(a[0],b[0]) +1 and
                min(a[1],b[1]) -1 <= py <= max(a[1],b[1]) +1):
                intersections.append(pt)

        if not intersections:
            return None

        # Wir wollen den "höchsten" sichtbaren Schnittpunkt => minimaler y
        intersections.sort(key=lambda P: P[1])
        return intersections[0]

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
            length2 = dx*dx + dy*dy
            if length2 < 25*25:
                continue
            c = y2 - m*x2
            out.append([x1, y1, x2, y2, m, c, length2])
        out.sort(key=lambda x: x[6], reverse=True)
        
        # --- NEU: parallele Linien zusammenführen ---
        #out = self._merge_parallel_lines(out)
        #out = self._merge_by_mc(out, 0.4, 50)

        return out[:10]

    def _perp(self, a):
        return np.array([-a[1], a[0]])

    def _calc_vp(self, segs):
        """
        segs: Liste von Liniensegmenten als [[x1,y1],[x2,y2]]
        """
        

        # === FALL A: keine Segmente ===
        if not segs:
            return None

        # === FALL B: nur EIN Segment => Ersatz-VP rechnen ===
        if len(segs) == 1:
            (p1,p2) = segs[0]
            x1,y1 = p1
            x2,y2 = p2
            pt = self._intersect_line_with_polygon(
                x1,y1, x2,y2,
                self.crop_poly
            )
            if pt is not None:
                return np.array(pt, dtype=float)
            else:
                # Falls Polygon-Schnitt fehlschlägt: fallback auf Linienverlängerung
                return np.array([(x1+x2)/2, min(y1,y2)], dtype=float)

        # === FALL C: mehrere Segmente => normale VP-Berechnung ===
        ints = []

        # 1) echte Schnittpunkte aus allen Segment-Kombinationen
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

        # 2) --- NEU: künstliche ROI-Schnittpunkte hinzufügen ---
        # obere Kante des Polygons
        p0 = np.array(self.crop_poly[0], dtype=float)
        p1 = np.array(self.crop_poly[1], dtype=float)

        for (p_start, p_end) in segs:
            x1, y1 = p_start
            x2, y2 = p_end

            # künstlicher Schnittpunkt Segment-Linie ↔ obere ROI-Kante
            roi_pt = self._intersect_line_with_polygon(x1, y1, x2, y2, [p0, p1, p1, p0])
            if roi_pt is not None:
                ints.append(np.array(roi_pt, dtype=float))

        # 3) Wenn keine Schnittpunkte: kein VP
        if not ints:
            return None

        # 4) Vor Median filtern: nur echte VP oberhalb der Referenzlinie
        valid = [pt for pt in ints if pt[1] < self.y_ref]

        if not valid:
            return None

        # 5) Median nur über gültige Punkte
        return np.median(np.array(valid), axis=0)


    def _calc_angle(self, vp):

        # ---------- NEU: Side-Signal berechnen ----------
        # liefert: "left", "right", "mixed", "none"
        self.lean_side = self.lean_side_flag(self.proc_lines)
        self.side = self.line_side_signal(self.proc_lines)
        if self.side == None: print("keine Seite erkannt")
        
        # -------------------------------------------------
        # Manuell? -> Slider fahren, Autowinkel trotzdem berechnen (nur nicht anwenden)
        manual = getattr(self, 'manual_override', False)
        if manual:
            try:
                self.drive(angle=int(self.manual_angle), speed=int(self.manual_speed))
            except Exception:
                pass

        if vp is None:
            if not manual:
                self.drive(angle=None, speed=0)
            return None

        dx = vp[0] - self.x_ref
        dy = abs(vp[1] - self.y_ref)
        if dy == 0:
            dy = 1.0

        angle_deg = math.degrees(math.atan2(dx, dy))
        angle_deg_ctl = angle_deg
        #straight_driving = abs(self.steering_angle < 91) and abs(self.steering_angle > 89)

        if self.side == "left" and dx < 0 and self.lean_side == 1: #Linien nur links, vp links von Mitte, Lane-Winkel nach rechts (==0)
            angle_deg_ctl *= 0.01
        elif self.side == "right" and dx > 0 and self.lean_side == 0: 
            angle_deg_ctl *= 0.01
        elif self.lean_side == 2: 
            angle_deg_ctl = 45
        elif self.lean_side == 3: 
            angle_deg_ctl = -45
        else:
            #angle_deg *= MIXED_FACTOR
            sf = self.speed_factor(self.speed)  # Kennlinienfaktor
            angle_deg_ctl *= sf
            print("NORM")
        
        servo_angle_raw = int(90 + angle_deg_ctl)
        servo_angle_raw = max(45, min(135, servo_angle_raw))
        self.last_servo_angle_raw = servo_angle_raw

        # Filter
        alpha = 0.25
        if self.servo_angle_filtered is None:
            self.servo_angle_filtered = servo_angle_raw
        else:
            self.servo_angle_filtered = (
                alpha * servo_angle_raw + (1 - alpha) * self.servo_angle_filtered
            )
        servo_angle = int(self.servo_angle_filtered)

        # Auto-drive nur wenn nicht manuell
        if not manual:
            self.drive(angle=servo_angle, speed=25)

        return angle_deg

    # -------------------- Overlay --------------------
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

        # Polygon
        if getattr(self, "crop_poly", None):
            pts = np.array(self.crop_poly, dtype=np.int32).reshape((-1, 1, 2))
            cv2.polylines(out, [pts], True, (255, 255, 255), 2)
            x0, y0 = self.crop_poly[0]
            cv2.putText(out, "ROI polygon", (min(max(0, x0+6), W-100), max(12, y0-6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        # Referenzlinie
        y_ref = getattr(self, 'y_ref', int(H * self.y_ref_frac))
        cv2.line(out, (0, y_ref), (W - 1, y_ref), (0, 200, 255), 1)
        cv2.putText(out, "ref", (6, max(10, y_ref - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 200, 255), 1)

        # Linien
        for (x1, y1, x2, y2, *_) in (self.proc_lines or []):
            cv2.line(out, (x1, y1), (x2, y2), (0, 255, 255), 3)

        # VP & Infos
        vp_txt = "VP: -"
        if self.proc_vp is not None:
            cx, cy = int(self.proc_vp[0]), int(self.proc_vp[1])
            cv2.circle(out, (cx, cy), 5, (255, 0, 255), -1)
            vp_txt = f"VP: ({cx},{cy})"

        angle_txt = "Angle: -"
        if self.proc_angle is not None:
            angle_txt = f"Angle: {self.proc_angle:.2f} deg"
        lines_txt = f"Lines: {len(self.proc_lines or [])}"
        side_txt = f"Side: {getattr(self, 'side', '-')}"
        servo_raw_txt = f"ServoRaw: {getattr(self, 'last_servo_angle_raw', '-')}"
        
        # NEU: Lean (Richtung) + optional Grad
        lean_side_txt = f"LeanSide: {getattr(self, 'lean_side', 'flat/none')}"
        #lean_deg = getattr(self, 'lines_lean_deg', None)
        #lean_val_txt = f"LeanDeg: {lean_deg:+.1f}°" if lean_deg is not None else "LeanDeg: -"


        pad = 6
        line_h = 18
        x = 6
        y_base = H - 6
        box_w = max(len(s) for s in (vp_txt, angle_txt, lines_txt)) * 9 + pad * 2
        box_h = line_h * 6 + pad * 2

        overlay = out.copy()
        cv2.rectangle(overlay, (x, y_base - box_h), (x + box_w, y_base), (0, 0, 0), -1)
        out[y_base - box_h:y_base, x:x + box_w] = cv2.addWeighted(
            overlay[y_base - box_h:y_base, x:x + box_w], 0.55,
            out[y_base - box_h:y_base, x:x + box_w], 0.45, 0
        )
        cv2.putText(out, vp_txt, (x + pad, y_base - pad - line_h * 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(out, angle_txt, (x + pad, y_base - pad - line_h * 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(out, lines_txt, (x + pad, y_base - pad - line_h * 3),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(out, side_txt, (x + pad, y_base - pad - line_h * 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(out, lean_side_txt, (x + pad, y_base - pad - line_h),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(out, servo_raw_txt, (x + pad, y_base - pad),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        return out

    # -------------------- Status & Streams --------------------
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
            "lines_count": len(self.proc_lines),
            # Debug:
            "mask_ratio": self.debug_mask_ratio,
            "edges_nz": self.debug_edges_nz,
            "manual_override": bool(self.manual_override)
        }

    def stop(self):
        self._stop = True

    # Streams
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