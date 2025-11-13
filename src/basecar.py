import time
from datetime import datetime

from helpers.basisklassen import FrontWheels, BackWheels
#import json
'''
Class to implement basic driving functions (steering, forward, backwards)
'''
class BaseCar():
    # MAX_ANGLE = 135
    # MIN_ANGLE = 45
    MAX_SPEED = 100
    MIN_SPEED = -100

    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90) -> None:
        
        self.__front_wheels = FrontWheels(turning_offset)
        self.__back_wheels = BackWheels(forward_A=forward_A, forward_B=forward_B)
        self.steering_angle = steering_angle
        self.__angles_dict = self.__front_wheels.get_angles()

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
    def speed(self, speed:int):
        """
            speed (_int_): _Speed of motors, [-100,100]_
        """
        if speed > BaseCar.MAX_SPEED:
            self.__speed = BaseCar.MAX_SPEED
        elif speed < BaseCar.MIN_SPEED:
            self.__speed = BaseCar.MIN_SPEED
        else:
            self.__speed = speed

        if self.__speed > 0:
            self.__back_wheels.forward()
        elif self.__speed < 0:
            self.__back_wheels.backward()
        else:
            self.stop()
        self.__back_wheels.speed = abs(self.__speed)

    @property
    def direction(self):
        if self.speed > 0:
            return 1
        elif self.speed < 0:
            return -1
        else:
            return 0

    @property
    def angles_dict(self):
        return self.__angles_dict

    def drive(self, angle: int = None, speed: int = None):
        if self.steering_angle != angle or self.speed != speed:
            if angle is not None:
                self.steering_angle = angle
            if speed is not None:
                self.speed = speed
            self.collect_data()
        

    def stop(self):
        """
        Sets the speed to 0. via backwheels.stop
        Sets steering_angle to 90
        """
        self.__back_wheels.stop()
        self.steering_angle = 90
        self.collect_data()
    
    def collect_data(self):
        date_time = datetime.now().strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: n.a.")

    def drive_mode_1(self):
        """
        Fahrmodus 1 - Vorwärts und Rückwärts:
        Das Auto fährt mit langsamer Geschwindigkeit etwa 3 Sekunden geradeaus, stoppt für etwa 1 Sekunde und fährt dann etwa 3 Sekunden rückwärts.
        ACHTUNG! Das Auto wird ein Stück fahren!
        """
        try:
            print("-> drive_mode_1() called")

            self.drive(self.angles_dict["straight"], 30)
            time.sleep(3)
            self.stop()
            time.sleep(1)
            self.drive(self.angles_dict["straight"], -30)
            time.sleep(3)
            self.stop()
        except KeyboardInterrupt:
            self.stop()
    def drive_mode_2(self):
        """
        Fahrmodus 2 - Kreisfahrt mit maximalem Lenkwinkel:
        Das Auto fährt 1 Sekunde geradeaus, dann für 8 Sekunden mit maximalen Lenkwinkel im Uhrzeigersinn und stoppt. 
        Dann soll das Auto diesen Fahrplan in umgekehrter Weise abfahren und an den Ausgangspunkt zurückkehren. 
        Die Vorgehensweise soll für eine Fahrt im entgegengesetzten Uhrzeigersinn wiederholt werden.
        """
        try:
            print("-> drive_mode_2() called")

            self.drive(self.angles_dict["straight"], 30)
            time.sleep(1)
            self.drive(self.angles_dict["right"], 30)
            time.sleep(8)
            self.stop()
            time.sleep(1)
            self.drive(self.angles_dict["right"], -30)
            time.sleep(8)
            self.drive(self.angles_dict["straight"], -30)
            time.sleep(1)
            self.stop()

            time.sleep(1)

            self.drive(self.angles_dict["straight"], 30)
            time.sleep(1)
            self.drive(self.angles_dict["left"], 30)
            time.sleep(8)
            self.stop()
            time.sleep(1)
            self.drive(self.angles_dict["left"], -30)
            time.sleep(8)
            self.drive(self.angles_dict["straight"], -30)
            time.sleep(1)
            self.stop()
        except KeyboardInterrupt:
            self.stop()