from helpers.basisklassen import *
import time
import json

class BaseCar():
    def __init__(self):
        self._steering_angle = 90  # geradeaus
        self._speed = 0            # stillstand
        self._direction = 1        # vorwärts
        self._frontwheels = FrontWheels()
        self._backwheels = BackWheels()

    @property
    def steering_angle(self):
        return self.steering_angle
        
    @steering_angle.setter
    def steering_angle(self, angle, int):
        if angle  > 135:
            angle = 135
        elif angle < 45:
            angle = 45
        self._steering_angle = angle
        self._frontwheels.turn(self._steering_angle)



