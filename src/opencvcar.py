from src.camcar import CamCar
import cv2
import numpy as np
import math

class OpenCvCar(CamCar):
    def __init__(self, turning_offset: int = 0, 
                 forward_A: int = 0, 
                 forward_B: int = 0, 
                 steering_angle: int = 90, 
                 speed: int = 0, 
                 flag_calibrated: bool = False,
                 filter_h: list = [0,180],
                 filter_s: list = [0,255],
                 filter_v: list = [0,255],
                 crop_h: list=[0,1],
                 crop_w: list=[0,1],
                 min_len_line: int= 20,
                 max_line_gap: int = 10,
                 line_thresh: int = 20,
                 edge: list= [0,255],
                 debug = True) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle, speed)
        self.__flag_calibrated = flag_calibrated
        self.__filter_h = filter_h
        self.__filter_s = filter_s
        self.__filter_v = filter_v
        self.__crop_h = crop_h
        self.__crop_w = crop_w
        self.__min_len_line = min_len_line
        self.__max_line_gap = max_line_gap
        self.__line_thresh = line_thresh
        self.__edge = edge
        self.__DEBUG = debug
        self.min_area = 1
        self.min_length = 1
        self.max_ratio = 100
    
    @property
    def flag_calibrated(self):
        return self.__flag_calibrated
    
    def get_lines(self, frame, edge: list= [0,255], line_thresh: int = 20, min_len_line: int = 20, max_line_gap: int = 10):
        if self.flag_calibrated:
            frame = cv2.Canny(frame, self.__edge[0], self.__edge[1])
            lines = cv2.HoughLinesP(
                frame, 1, np.pi / 180,
                threshold=self.__line_thresh,
                minLineLength=self.__min_len_line,
                maxLineGap=self.__max_line_gap
            )
            return frame, lines
        else:
            frame = cv2.Canny(frame, edge[0], edge[1])
            lines = cv2.HoughLinesP(
                frame, 1, np.pi / 180,
                threshold=line_thresh,
                minLineLength=min_len_line,
                maxLineGap=max_line_gap
            )
            return frame, lines
        
    def compute_filters(self,frame, filter_h:list= [0,180], filter_s: list =[0,255], filter_v: list =[0,255], crop_h:list =[0,1], crop_w: list = [0,1]):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        h, w, _ = hsv.shape
        if self.flag_calibrated:
            hsv = hsv[
                int(self.__crop_h[0] * h):int(self.__crop_h[1] * h),
                int(self.__crop_w[0] * w):int(self.__crop_w[1] * w)
            ]
            filtered = cv2.inRange(
                hsv,
                np.array([self.__filter_h[0], self.__filter_s[0], self.__filter_v[0]]),
                np.array([self.__filter_h[1], self.__filter_s[1], self.__filter_v[1]])
            )
            median_blurred = cv2.medianBlur(filtered, 13)

            return median_blurred, hsv
        else:
            hsv = hsv[
                int(crop_h[0] * h):int(crop_h[1] * h),
                int(crop_w[0] * w):int(crop_w[1] * w)
            ]
            filtered = cv2.inRange(
                hsv,
                np.array([filter_h[0], filter_s[0], filter_v[0]]),
                np.array([filter_h[1], filter_s[1], filter_v[1]])
            )
            median_blurred = cv2.medianBlur(filtered, 13)

            return median_blurred, hsv
        
    def adaptive_filter(self, frame_hsv, mask_hsv, blocksize_h: int=3, constant_h: int =2, blocksize_s: int=3, constant_s: int =2, blocksize_v: int=3, constant_v: int =2):
        h, s, v = cv2.split(frame_hsv)
        #h_adaptive_thresh_mask = cv2.adaptiveThreshold(h, 255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, blocksize_h, constant_h)
        s_adaptive_thresh_mask = cv2.adaptiveThreshold(s, 255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, blocksize_s, constant_s)
        v_adaptive_thresh_mask = cv2.adaptiveThreshold(v, 255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, blocksize_v, constant_v)

        kernel = np.ones((5, 5), np.uint8)
        s_adaptive_thresh_mask = cv2.dilate(s_adaptive_thresh_mask, kernel, iterations=1)
        v_adaptive_thresh_mask = cv2.dilate(v_adaptive_thresh_mask, kernel, iterations=1)
        
        final_mask = cv2.bitwise_and(mask_hsv, s_adaptive_thresh_mask)
        final_mask = cv2.bitwise_and(final_mask, v_adaptive_thresh_mask)

        final_mask = cv2.erode(final_mask, kernel, iterations=1)
        return final_mask

    # def calculate_angle_with_contours(self, mask) -> int:
    #     try:
    #         contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    #         #print(f"Found {len(contours)} contours")
    #         angle_sum = 0
    #         #average_angle = 0

    #         filtered_contours = []
    #         for cnt in contours:
    #             area = cv2.contourArea(cnt)
    #             #print(f"Contour area: {area}, min_area: {self.min_area}")
    #             if area < self.min_area:
    #                 continue
    #             rect = cv2.minAreaRect(cnt)
    #             rw, rh = rect[1]
    #             length = math.sqrt(rw**2 + rh**2)
    #             #print(f"Length: {length}, min_length: {self.min_length}")
    #             if length < self.min_length:
    #                 continue
    #             ratio = min(rw,rh)/max(rw,rh)
    #             #print(f"Ratio: {ratio}, max_ratio: {self.max_ratio}")
    #             if ratio > self.max_ratio:
    #                 continue
    #             filtered_contours.append(cnt)
            
    #         if not filtered_contours:
    #             return None

    #         frame_h, frame_w = mask.shape[:2]
    #         car_x = frame_w/2
    #         car_y = frame_h*0.9
    #         for cnt in filtered_contours:
    #             vx, vy, x0, y0 = cv2.fitLine(cnt, cv2.DIST_L2, 0, 0.01, 0.01)
    #             x0 = x0[0]
    #             y0 = y0[0]
    #             vx = vx[0]
    #             vy = vy[0]
    #             print(f"x0:{x0:.2f} y0:{y0:.2f} vx:{vx:.2f} vy:{vy:.2f} ")

    #             dx = x0 -car_x
    #             dy = y0 -car_y

    #             norm = np.hypot(vx, vy)
    #             vx /= norm
    #             vy /= norm


    #             angle_rad = np.arctan2(
    #                 dx * vy - dy * vx,
    #                 dx * vx + dy * vy)

    #             #angle_rad = np.arctan2(vy, vx)
    #             print(f"angle_rad:{angle_rad:.2f}")
    #             angle = np.degrees(angle_rad)
    #             print(f"angle:{angle:.2f}")
    #             # if angle < 0:
    #             #     angle += 180
                
                

    #             print(f"dx:{dx:.2f} dy:{dy:.2f} vx:{vx:.2f} vy:{vy:.2f} angle_rad:{angle_rad:.2f} angle:{angle:.2f} ")
    #             #angle = 90 + angle
    #             #angle = 90 - angle
    #             angle_sum += angle 

    #             print(f"angle_sum: {angle_sum}, angle: {angle}")
    #             if self.__DEBUG:
    #                 print(f"angle:{angle:.2f} length:{length:.2f} weight:{0:.2f} x0;y0: {x0};{y0} vx;vy: {vx};{vy} angle_sum:{angle_sum}")
    #         #if weight_sum > 0:
    #         #average_angle = angle_sum / len(filtered_contours)
    #         average_angle = angle
    #         #    if self.__DEBUG:
    #         print(f"average_angle:{average_angle:.2f}")
    #         print("*"*30)
    #         return int(average_angle) #) + 0.5)
    #     except:
    #         return None

    def calculate_angle_with_contours(self, mask) -> int:
        try:
            import cv2
            import numpy as np
            import math

            contours, _ = cv2.findContours(
                mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE
            )

            filtered_contours = []

            # --- 1. Konturen filtern ---
            for cnt in contours:
                area = cv2.contourArea(cnt)
                if area < self.min_area:
                    continue

                rect = cv2.minAreaRect(cnt)
                rw, rh = rect[1]
                length = math.hypot(rw, rh)
                if length < self.min_length:
                    continue

                ratio = min(rw, rh) / max(rw, rh)
                if ratio > self.max_ratio:
                    continue

                filtered_contours.append(cnt)

            if not filtered_contours:
                return None

            # --- 2. Fahrzeugposition im Bild ---
            frame_h, frame_w = mask.shape[:2]
            car_x = frame_w / 2
            car_y = frame_h * 0.9

            angle_sum = 0.0

            # --- 3. Jede gültige Linie auswerten ---
            for cnt in filtered_contours:
                vx, vy, x0, y0 = cv2.fitLine(
                    cnt, cv2.DIST_L2, 0, 0.01, 0.01
                )

                vx, vy = float(vx), float(vy)
                x0, y0 = float(x0), float(y0)

                # --- Richtungsvektor normieren ---
                norm = math.hypot(vx, vy)
                if norm < 1e-6:
                    continue
                vx /= norm
                vy /= norm

                # --- 4. Lookahead-Punkt auf der Linie ---
                y_target = int(frame_h * 0.6)

                if abs(vy) < 1e-3:
                    continue

                t = (y_target - y0) / vy
                x_target = x0 + t * vx

                # --- 5. Lenkwinkel aus Bildgeometrie ---
                print(f"DEBUG dx={dx:.2f}, dy={dy:.2f}")
                dx = x_target - car_x
                dy = car_y - y_target   # nach vorne positiv

                angle_rad = math.atan2(dx, dy)
                angle_deg = math.degrees(angle_rad)

                # --- 6. Mapping auf Servo (45–135) ---
                servo_angle = 90 + angle_deg
                servo_angle = max(45, min(135, servo_angle))

                angle_sum += servo_angle

                #if self.__DEBUG:
                print(
                    f"x0:{x0:.1f} y0:{y0:.1f} "
                    f"vx:{vx:.2f} vy:{vy:.2f} "
                    f"x_target:{x_target:.1f} y_target:{y_target} "
                    f"servo:{servo_angle:.1f}"
                )

            # --- 7. Mittelwert ---
            average_angle = servo_angle#angle_sum / len(filtered_contours)
            return int(round(average_angle))

        except Exception as e:
            if self.__DEBUG:
                print("Error in calculate_angle_with_contours:", e)
            return None


    def calculate_angle_with_lines(self, lines: np.ndarray) -> int:
        if isinstance(lines, np.ndarray):
            angle_sum = 0
            weight_sum = 0
            average_angle = 0
            for line in lines:
                x1, y1, x2, y2 = line[0]

                angle = math.degrees(math.atan2(y2-y1, x2-x1))
                if angle < 0:
                    angle +=180

                length = math.sqrt((x2-x1)**2 + (y2-y1)**2)
                vertical_position = y1 + y2

                weight = vertical_position**2 + length**2

                angle_sum += angle * weight
                weight_sum += weight
                if self.__DEBUG:
                    print(f"angle:{angle:.2f} length:{length:.2f} weight:{weight:.2f} x1;y1: {x1};{y1} x2;y2: {x2};{y2} angle_sum:{angle_sum}")
            if weight_sum > 0:
                average_angle = angle_sum / weight_sum
                if self.__DEBUG:
                    print(average_angle)
                    print("*"*30)
                return int(average_angle + 0.5)
        return None

    @property
    def frame(self):
        frame = super().frame
        if frame is None:
            return None
        
        median_blurred, hsv  = self.compute_filters(frame)
        angle = self.calculate_angle_with_contours(median_blurred)
        
        copy_frame = frame.copy()
        cv2.putText(
            copy_frame,
            f"Angle: {angle}",
            (30, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.2,
            (0, 0, 255),
            2,
            cv2.LINE_AA
        )
        return copy_frame
