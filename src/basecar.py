from helpers.basisklassen import FrontWheels, BackWheels
'''
Class to implement basic driving functions (steering, forward, backwards)
'''
class BaseCar():
    # MAX_ANGLE = 135
    # MIN_ANGLE = 45
    MAX_SPEED = 100
    MIN_SPEED = -100

    def __init__(self, turning_offset:int = 0, steering_angle:int = 90) -> None:
        self.__front_wheels = FrontWheels(turning_offset)
        self.__back_wheels = BackWheels()
        self.steering_angle = steering_angle
        '''self.__steering_angle = FrontWheels(turning_offset)  
        self.__speed
        self.__direction'''

    # Getter steering_angle
    @property
    def steering_angle(self):
        return self.__steering_angle

    # Setter steering_angle
    @steering_angle.setter
    def steering_angle(self, angle: int):
        """min 45° / max 135° angle is set in basisklassen.py
           if angle exceeds boundaries, steering angle is set to min/max value
        Args:
            angle (int): steering_angle for turning
        """
        self.__steering_angle = angle
        self.__front_wheels.turn(angle)

    # Getter speed
    @property
    def speed(self):
        return self.__speed
    
    # Setter speed
    @speed.setter
    def speed(self, speed):
        if speed > BaseCar.MAX_SPEED:
            self.__speed = BaseCar.MAX_SPEED
        elif speed < BaseCar.MIN_SPEED:
            self.__speed = BaseCar.MIN_SPEED
        else:
            self.__speed = speed

    @property
    def direction(self):
        pass


    def drive(self):
        pass

    def stop(self):
        pass
