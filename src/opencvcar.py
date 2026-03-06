from src.camcar import CamCar
import cv2
import numpy as np

class OpenCvCar(CamCar):
    """Classe CamCar inherits all the attributes of Basecar and additionally offers access to the live camera.

    Attributes:
        __flag_calibrated (flag_calibrated):
        __filter_h (filter_h): Object to filter the H-value in HSV-Color Space
        __filter_s (filter_s): Object to filter the S-value in HSV-Color Space
        __filter_v (filter_v): Object to filter the V-value in HSV-Color Space
        __crop_h (crop_h): crop the picture in vertical
        __crop_w (crop_w): crop the picture in width
        __min_len_line (min_len_line): min line length for evaluation
        __max_line_gap (max_line_gap): min line gap for evaluation
        __line_thresh (line_thresh):???????????
        __edge (edge): edge calibration

    Methods:
            
    """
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
                 edge: list= [0,255]) -> None:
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

