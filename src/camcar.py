from src.basecar import BaseCar
from helpers.basisklassen_cam import Camera

class CamCar(BaseCar):
    def __init__(self, turning_offset: int = 0, forward_A: int = 0, forward_B: int = 0, steering_angle: int = 90, speed: int = 0) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle, speed)
        self.cam = Camera()

    @property
    def frame(self):
        if self.cam.check():
            return self.cam.get_frame()
        return None

    