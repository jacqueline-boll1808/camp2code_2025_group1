import time

from helpers.basisklassen import FrontWheels, BackWheels
import json
'''
Class to implement basic driving functions (steering, forward, backwards)
'''
class BaseCar():
    # MAX_ANGLE = 135
    # MIN_ANGLE = 45
    MAX_SPEED = 100
    MIN_SPEED = -100

    def __init__(self, turning_offset:int = 0, steering_angle:int = 90) -> None:
        try:
            with open("helpers/config.json", "r") as f:
                data = json.load(f)
                turning_offset = data["turning_offset"]
                forward_A = data["forward_A"]
                forward_B = data["forward_B"]
                # print("Daten in config.json:")
                # print(" - Turning Offset: ", turning_offset)
                # print(" - Forward A: ", forward_A)
                # print(" - Forward B: ", forward_B)
        except:
            print("Keine geeignete Datei config.json gefunden!")
        else:
            print("config.json geladen...")
            #x = input(' Drücken Sie ENTER zum Start.')
            #self.__back_wheels
            #fw = FrontWheels(turning_offset=turning_offset)
            
        self.__front_wheels = FrontWheels(turning_offset)
        self.__back_wheels = BackWheels(forward_A=forward_A, forward_B=forward_B)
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


    def drive(self, angle: int = None, speed: int = None):
        if angle is not None:
            self.steering_angle = angle
        if speed is not None:
            self.speed = speed
        

    def stop(self):
        """
        Sets the speed to 0. via backwheels.stop
        """
        self.__back_wheels.stop()

    def drive_mode_1(self):
        """
        Fahrmodus 1 - Vorwärts und Rückwärts:
        Das Auto fährt mit langsamer Geschwindigkeit etwa 3 Sekunden geradeaus, stoppt für etwa 1 Sekunde und fährt dann etwa 3 Sekunden rückwärts.
        ACHTUNG! Das Auto wird ein Stück fahren!
        """
        print("-> drive_mode_1() called")
        angels_dict = self.__front_wheels.get_angles()

        self.drive(angels_dict["straight"], 30)
        time.sleep(3)
        self.stop()
        time.sleep(1)
        self.drive(angels_dict["straight"], -30)
        time.sleep(3)
        self.stop()

    def drive_mode_2(self):
        """
        Fahrmodus 2 - Kreisfahrt mit maximalem Lenkwinkel:
        Das Auto fährt 1 Sekunde geradeaus, dann für 8 Sekunden mit maximalen Lenkwinkel im Uhrzeigersinn und stoppt. 
        Dann soll das Auto diesen Fahrplan in umgekehrter Weise abfahren und an den Ausgangspunkt zurückkehren. 
        Die Vorgehensweise soll für eine Fahrt im entgegengesetzten Uhrzeigersinn wiederholt werden.
        """
        print("-> drive_mode_2() called")
        angels_dict = self.__front_wheels.get_angles()

        self.drive(angels_dict["straight"], 30)
        time.sleep(1)
        self.drive(angels_dict["right"], 30)
        time.sleep(8)
        self.stop()
        time.sleep(1)
        self.drive(angels_dict["right"], -30)
        time.sleep(8)
        self.drive(angels_dict["straight"], -30)
        time.sleep(1)
        self.stop()

        time.sleep(1)

        self.drive(angels_dict["straight"], 30)
        time.sleep(1)
        self.drive(angels_dict["left"], 30)
        time.sleep(8)
        self.stop()
        time.sleep(1)
        self.drive(angels_dict["left"], -30)
        time.sleep(8)
        self.drive(angels_dict["straight"], -30)
        time.sleep(1)
        self.stop()