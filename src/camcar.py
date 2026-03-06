from src.basecar import BaseCar
from helpers.basisklassen_cam import Camera
IMAGE_WIDTH=320                 #width of images to save
IMAGE_HEIGHT=240                #height of images to save
class CamCar(BaseCar):

    """requests all the properties of Basecar and additionally received the camera query
       for reading the live images 
    """
    def __init__(self, turning_offset: int = 0, forward_A: int = 0, forward_B: int = 0, steering_angle: int = 90, speed: int = 0) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle, speed)
        config_cam = dict(skip_frame=1, buffersize=1, colorspace="rgb", height=IMAGE_HEIGHT, width=IMAGE_WIDTH)
        self.__cam = Camera(**config_cam)

    @property
    def frame(self):
        if self.__cam.check():
            return self.__cam.get_frame()
        return None

    