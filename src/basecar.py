import time
from datetime import datetime
import pandas as pd
import logging
import os

from helpers.basisklassen import FrontWheels, BackWheels

'''
Class to implement basic driving functions (steering, forward, backwards)
'''
class BaseCar():
    MAX_SPEED = 100
    MIN_SPEED = -100

    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90, speed: int = 0) -> None:
        
        self.__front_wheels = FrontWheels(turning_offset)
        self.__back_wheels = BackWheels(forward_A=forward_A, forward_B=forward_B)
        self.steering_angle = steering_angle
        self.__angles_dict = self.__front_wheels.get_angles()
        self.__speed = speed
        self.driving_dataframe = pd.DataFrame(columns=["timestamp", "speed", "steering_angle", "direction"])
        self.stop_requested = False

    # Getter steering_angle
    @property
    def steering_angle(self) -> int:
        """returns current steering angle of front wheels

        Returns:
            int: current steering angle of car, values between [45, 135]
        """
        return self.__steering_angle

    # Setter steering_angle
    @steering_angle.setter
    def steering_angle(self, angle: int) -> None:
        """min 45° / max 135° angle is set in basisklassen.py
           if angle exceeds boundaries, steering angle is set to min/max value
        Args:
            angle (int): steering_angle for turning
        """
        self.__steering_angle = angle
        self.__front_wheels.turn(angle)

    # Getter speed
    @property
    def speed(self) -> int:
        """returns current speed

        Returns:
            int: current speed of backwheels, values between [-100,100]
        """
        return self.__speed
    
    # Setter speed
    @speed.setter
    def speed(self, speed:int) -> None:
        """
            speed (int): Speed of motors to be set, [-100,100]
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
    def direction(self) -> int:
        if self.speed > 0:
            return 1
        elif self.speed < 0:
            return -1
        else:
            return 0

    @property
    def angles_dict(self) -> dict:
        return self.__angles_dict

    def drive(self, angle: int = None, speed: int = None) -> None:
        """Method to set steering angle and/or speed of car

        Args:
            angle (int, optional): steering angle to be set. Values between [45, 135]. Defaults to None.
            speed (int, optional): speed to be set. Values between [-100, 100]. Defaults to None.
        """
        if self.steering_angle != angle or self.speed != speed:
            if angle is not None:
                self.steering_angle = angle
            if speed is not None:
                self.speed = speed
            self.collect_data()
        
    def should_stop(self):
        return self.stop_requested
    
    def safe_sleep(self, duration):
        for _ in range(int(duration * 20)):   # 20 checks pro Sekunde
            if self.should_stop():
                return
            time.sleep(0.05)

    
    def sleep_or_abort(self, t):
        for _ in range(int(t * 10)):   # t Sekunden in 0.1s Schritte aufteilen
            if self.abort:             # wurde STOP gedrückt?
                return True            # -> abbrechen
            time.sleep(0.1)
        return False                    # -> regulär fertig geschlafen


    def stop(self) -> None:
        """
        Sets the speed to 0. via backwheels.stop
        Sets steering_angle to 90
        """
        self.stop_requested=True
        self.__back_wheels.stop()
        self.steering_angle = 90
        self.collect_data()
    
    def collect_data(self):
        date_time = datetime.now()
        date_time_string = date_time.strftime("%Y-%m-%d %H:%M:%S")

        # Ultraschall sicher abfragen
        try:
            distance = self.__ultrasonic.distance()
        except Exception:
            distance = None   # Distanz unbekannt, Fehler wird abgefangen

        print(f"{date_time_string}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {distance}")

        self.driving_dataframe.loc[len(self.driving_dataframe)] = [
            date_time,
            self.speed,
            self.steering_angle,
            self.direction,
            distance
    ]


    def drive_mode_1(self) -> None:
        """
        Fahrmodus 1 - Vorwärts und Rückwärts:
        Das Auto fährt mit langsamer Geschwindigkeit etwa 3 Sekunden geradeaus, stoppt für etwa 1 Sekunde und fährt dann etwa 3 Sekunden rückwärts.
        ACHTUNG! Das Auto wird ein Stück fahren!
        """
        self.stop_requested=False
        try:
            print("-> drive_mode_1() called")

            self.drive(self.angles_dict["straight"], 30)
            if self.sleep_or_abort(3): return
            self.stop()
            if self.sleep_or_abort(1): return
            self.drive(self.angles_dict["straight"], -30)
            if self.sleep_or_abort(3): return
            self.stop()
        except KeyboardInterrupt:
            self.stop()
    def drive_mode_2(self) -> None:
        """
        Fahrmodus 2 - Kreisfahrt mit maximalem Lenkwinkel:
        Das Auto fährt 1 Sekunde geradeaus, dann für 8 Sekunden mit maximalen Lenkwinkel im Uhrzeigersinn und stoppt. 
        Dann soll das Auto diesen Fahrplan in umgekehrter Weise abfahren und an den Ausgangspunkt zurückkehren. 
        Die Vorgehensweise soll für eine Fahrt im entgegengesetzten Uhrzeigersinn wiederholt werden.
        """
        self.stop_requested=False
        try:
            print("-> drive_mode_2() called")

            self.drive(self.angles_dict["straight"], 30)
            if self.sleep_or_abort(1): return
            self.drive(self.angles_dict["right"], 30)
            if self.sleep_or_abort(8): return
            self.stop()
            if self.sleep_or_abort(1): return
            self.drive(self.angles_dict["right"], -30)
            if self.sleep_or_abort(8): return
            self.drive(self.angles_dict["straight"], -30)
            if self.sleep_or_abort(1): return
            self.stop()

            time.sleep(1)

            self.drive(self.angles_dict["straight"], 30)
            if self.sleep_or_abort(1): return
            self.drive(self.angles_dict["left"], 30)
            if self.sleep_or_abort(8): return
            self.stop()
            if self.sleep_or_abort(1): return
            self.drive(self.angles_dict["left"], -30)
            if self.sleep_or_abort(8): return
            self.drive(self.angles_dict["straight"], -30)
            if self.sleep_or_abort(1): return
            self.stop()
        except KeyboardInterrupt:
            self.stop()

    def export_log(self, output_path):
        print(self.driving_dataframe)
        #logger.info(car.driving_dataframe, extra={'header': "Aufzeichnung Datenlogger"})
        # DataFrame als String ins Log schreiben
        logging.info("\n" + self.driving_dataframe.to_string(index=False))
        self.driving_dataframe.to_csv(output_path, mode='a', na_rep='0', index=False, header=not os.path.exists(output_path))    