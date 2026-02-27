from src.sensorcar import *
from helpers.basisklassen_cam import Camera
import cv2



class CamCar(SensorCar):
    SUBINDEX_FACTOR = 1.2       #factor to be used while calculating the subindex to get a smooth transition between indexes
    

    def __init__(self,
                 turning_offset:int = 0,
                 forward_A:int = 0, 
                 forward_B:int = 0, 
                 steering_angle:int = 90, 
                 speed: int = 0, 
                 references_high: list = [300, 300, 300, 300, 300], 
                 references_low: list = [0, 0, 0, 0, 0], 
                 background_threshold: float = 0.85, 
                 steering_multiplier:float = 1.2,
                 cam = None) -> None:
                

        super().__init__(turning_offset, forward_A, forward_B, steering_angle, speed)
        self.driving_dataframe = pd.DataFrame(columns=["timestamp", "speed", "steering_angle", "direction", "distance", "references"])
        self.__infrared = Infrared()
        self.__references_high = np.array(references_high)
        self.references_low = np.array(references_low)
        self.__background_threshold = background_threshold
        self.__steering_multiplier = steering_multiplier
        self.__percentages = [0,0,0,0,0]
        self.cam = cam if cam else Camera()


    def generate_stream(self):
        while True:
            frame = self.cam.get_frame()
            _, frame_as_jpeg = cv2.imencode(".jpeg", frame)
            frame_in_bytes = frame_as_jpeg.tobytes()

            frame_as_string = (b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n')
            
            yield frame_as_string

