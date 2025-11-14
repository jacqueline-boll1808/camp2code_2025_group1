from helpers.basisklassen import *
import time
import json

class BaseCar():
    def __init__(self):
        self._steering_angle = None     # geradeaus
        self._speed = None              # stillstand
        self._direction = None          # vorwärts
        self._frontwheels = FrontWheels()
        self._backwheels = BackWheels()

    @property
    def steering_angle(self):
        return self._steering_angle
        
    @steering_angle.setter
    def steering_angle(self, value: int):
        if value  > 135:
            value = 135
        elif value < 45:
            value = 45
        self._steering_angle = value
        self._frontwheels.turn(self._steering_angle)

    @property
    def speed(self):
        return self._speed
    
    @speed.setter
    def speed(self, value: int):
        if value > 100:
            value = 100
        elif value < -100:
            value = -100
        self._speed = value

        if value > 0:
            self._backwheels.forward()
        elif value < 0:
            self._backwheels.backward()
        else:
            self._backwheels.stop()            

        #Hardware ansteuern (abs entfernt Vorzeichen)
        self._backwheels.speed = abs(value)

    @property
    def direction(self):
        if self.speed > 0:
            return 1
        elif self.speed < 0:
            return -1
        else:
            return 0

    def drive(self, steering_angle: int = None, speed: int = None):
        if steering_angle is not None:
            self.steering_angle = steering_angle
        if speed is not None:
            self.speed = speed
        print(f"steering_angle: {self.steering_angle}, speed: {self.speed}, direction: {self.direction}")

    def stop(self):
        self._backwheels.stop()
        self.steering_angle = 90
        print(f"steering_angle: {self.steering_angle}, speed: {self.speed}, direction: {self.direction} --> STOP <--")

    #Fahrmodus 1
    def Fahrmodus1(self):
        self.drive(90,30)
        time.sleep(3)
        self.stop()
        time.sleep(1)
        self.drive(90,-30)
        time.sleep(3)
        self.stop()

    #Fahrmodus 2
    def Fahrmodus2(self):
        self.drive(90,30)
        time.sleep(1)
        self.drive(135,30)
        time.sleep(8)
        self.stop()
        time.sleep(1)
        self.drive(135,-30)
        time.sleep(8)
        self.stop()
        time.sleep(1)
        self.drive(90,-30)
        time.sleep(1)
        self.stop()
        time.sleep(1)
        self.drive(90,30)
        time.sleep(1)
        self.drive(45,30)
        time.sleep(8)
        self.stop()
        time.sleep(1)
        self.drive(45,-30)
        time.sleep(8)
        self.stop()
        time.sleep(1)
        self.drive(90,-30)
        time.sleep(1)
        self.stop()
        time.sleep(1)

car = BaseCar()
car.Fahrmodus1()


"""if __name__ == "__main__":
    car = BaseCar()
    print(car.speed)"""