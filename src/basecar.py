"""
    Information: class for basic driving functions phase 1
    File name: basecar.py
    Author: Christian Bauer, Jacqueline Boll, Patrick Nardone, Michael Dornseifer
    Date created: 2025-11-11
    Date last modified: 2025-11-21
    Python Version: 3.7
    Usage: call python3 dash_app.py or python3 main.py
"""
import time
from datetime import datetime
import pandas as pd
import logging
import os
from helpers.basisklassen import FrontWheels, BackWheels

class BaseCar():
    """
        Class to set up basic driving functions and logging

        Attributes:
            __front_wheels (FrontWheels): Object to set steering angle of Frontwheels
            __back_wheels (BackWheels): Object to set speed of Backwheels
            __angles_dict (dict): Dictionary with steering angles for left, right and straight driving
            __speed (int): Speed for Backwheels
            driving_dataframe (DataFrame): DataFrame to write logged data to
            stop_requested (bool): Bool to decide if stop is end of driving mode or stop is part of driving mode

        Methods:
            drive (angle: int = None, speed: int = None): Sets steering angle and speed to angle and speed
            stop (end: bool): Sets wheel speed to 0 and steering angle to 90, sets stop_requested to end
            should_stop (): Returns stop_requested
            safe_sleep (duration): sleep for duration while listening to the state of stop_requested
            collect_data (): Logs driving data to driving_dataframe
            drive_mode_1 (): Starts drive mode 1
            drive_mode_2 (): Starts drive mode 2
            export_log (output_path: str): Exports driving_dataframe for postprocessing
            
        Properties:
            steering_angle (int): Set/Get steering_angle of Frontwheels
            speed (int): Set/Get speed of Backwheels
            direction (int): Get direction of Backwheels 
            angles_dict (dict): Get dictionary with angles for driving left, right and straight
    """
    
    MAX_SPEED = 100
    MIN_SPEED = -100

    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90, speed: int = 0) -> None:
        """
        Constructs attributes for BaseCar

        Args:
            turning_offset (int, optional): Turning offset as angle for steering angle. Defaults to 0.
            forward_A (int, optional): Sets direction of left backwheel. Defaults to 0.
            forward_B (int, optional): Sets direction of right backwheel. Defaults to 0.
            steering_angle (int, optional): Sets initial steering angle for frontwheels. Defaults to 90.
            speed (int, optional): Sets initial speed for backwheels. Defaults to 0.
        """
        self.__front_wheels = FrontWheels(turning_offset)
        self.__back_wheels = BackWheels(forward_A=forward_A, forward_B=forward_B)
        self.steering_angle = steering_angle
        self.__angles_dict = self.__front_wheels.get_angles()
        self.__speed = speed
        self.driving_dataframe = pd.DataFrame(columns=["timestamp","speed","steering_angle","direction"])
        self.stop_requested = False

    # Getter steering_angle
    @property
    def steering_angle(self) -> int:
        """
        returns current steering angle of front wheels
 
        Returns:
            int: current steering angle of car, values between [45, 135]
        """
        return self.__steering_angle
 
    # Setter steering_angle
    @steering_angle.setter
    def steering_angle(self, angle: int) -> None:
        """
        min 45° / max 135° angle is set in basisklassen.py
        if angle exceeds boundaries, steering angle is set to min/max value

        Args:
            angle (int): steering_angle for turning
        """
        self.__steering_angle = angle
        self.__front_wheels.turn(angle)

    # Getter speed
    @property
    def speed(self) -> int:
        """
        returns current speed

        Returns:
            int: current speed of backwheels, values between [-100,100]
        """
        return self.__speed
    
    # Setter speed
    @speed.setter
    def speed(self, speed:int) -> None:
        """
        Sets speed for backwheels

        Args:
            speed (int): new speed value for backwheels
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
            self.__back_wheels.stop()
        self.__back_wheels.speed = abs(self.__speed)

    @property
    def direction(self) -> int:
        """
        Returns direction of Backwheels. 1 is forward, -1 is backward, 0 is stop

        Returns:
            int: turning direction of backwheels
        """
        if self.speed > 0: return 1
        elif self.speed < 0: return -1
        return 0

    @property
    def angles_dict(self) -> dict:
        """
        Returns dictionary of angles for left, right and straight driving. 

        Returns:
            dict: dictionary with keys 'left', 'right' and 'straight' for steering angles
        """
        return self.__angles_dict

    def drive(self, angle: int = None, speed: int = None) -> None:
        """
        Method to set steering angle and/or speed of car

        Args:
            angle (int, optional): steering angle to be set. Values between [45, 135]. Defaults to None.
            speed (int, optional): speed to be set. Values between [-100, 100]. Defaults to None.
        """
        if angle is not None and self.steering_angle != angle:
            self.steering_angle = angle
        if speed is not None and self.speed != speed:
            self.speed = speed
        self.collect_data()
        
    def should_stop(self) ->bool:
        """
        Returns attribute stop_requested

        Returns:
            bool: stop_requested 
        """
        return self.stop_requested

    def safe_sleep(self, duration: int) -> None:
        """
        Sets sleep timer for duration while checking for stop requests

        Args:
            duration (int): sleep duration 
        """
        for _ in range(int(duration * 20)):
            if self.should_stop():
                break
            time.sleep(0.05)
    
    def stop(self, end: bool) -> None:
        """
        Sets backwheel speed to 0 and steering angle to 90, sets stop_requested to end

        Args:
            end (bool): True if is end stop, False if it is short stop
        """
        if end:
            self.stop_requested = True
        else:
            self.stop_requested = False

        self.__back_wheels.stop()
        self.steering_angle = 90
        self.__speed = 0
        self.collect_data()
    
    def collect_data(self) -> None:
        """
        Logging of driving data to driving_dataframe
        """
        date_time = datetime.now()
        date_time_string = date_time.strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time_string}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: n.a.")
        self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction]
    

    # Mode 1
    def drive_mode_1(self) -> None:
        """
        Fahrmodus 1 - Vorwärts und Rückwärts:
        Das Auto fährt mit langsamer Geschwindigkeit etwa 3 Sekunden geradeaus, stoppt für etwa 1 Sekunde und fährt dann etwa 3 Sekunden rückwärts.
        ACHTUNG! Das Auto wird ein Stück fahren!
        """
        try:
            self.stop_requested = False
            self.drive(self.angles_dict["straight"], 30)
            self.safe_sleep(3)
            if self.should_stop(): return
            self.stop(False)
            self.safe_sleep(1)
            if self.should_stop(): return
            self.drive(self.angles_dict["straight"], -30)
            self.safe_sleep(3)
            if self.should_stop(): return
            self.stop(True)
        except KeyboardInterrupt: 
            self.stop(True)

    # Mode 2
    def drive_mode_2(self) -> None:
        """
        Fahrmodus 2 - Kreisfahrt mit maximalem Lenkwinkel:
        Das Auto fährt 1 Sekunde geradeaus, dann für 8 Sekunden mit maximalen Lenkwinkel im Uhrzeigersinn und stoppt. 
        Dann soll das Auto diesen Fahrplan in umgekehrter Weise abfahren und an den Ausgangspunkt zurückkehren. 
        Die Vorgehensweise soll für eine Fahrt im entgegengesetzten Uhrzeigersinn wiederholt werden.
        """
        try:
            self.stop_requested = False
            # Rechtskreise
            self.drive(self.angles_dict["straight"], 30)
            self.safe_sleep(1)
            if self.should_stop(): return
            self.drive(self.angles_dict["right"], 30)
            self.safe_sleep(8)
            if self.should_stop(): return
            self.stop(False)
            self.safe_sleep(1)
            if self.should_stop(): return
            self.drive(self.angles_dict["right"], -30)
            self.safe_sleep(8)
            if self.should_stop(): return
            self.drive(self.angles_dict["straight"], -30)
            self.safe_sleep(1)
            if self.should_stop(): return
            self.stop(False)
            self.safe_sleep(1)
            # Linkskreise
            self.drive(self.angles_dict["straight"], 30)
            self.safe_sleep(1)
            if self.should_stop(): return
            self.drive(self.angles_dict["left"], 30)
            self.safe_sleep(8)
            if self.should_stop(): return
            self.stop(False)
            self.safe_sleep(1)
            if self.should_stop(): return
            self.drive(self.angles_dict["left"], -30)
            self.safe_sleep(8)
            if self.should_stop(): return
            self.drive(self.angles_dict["straight"], -30)
            self.safe_sleep(1)
            if self.should_stop(): return
            self.stop(True)

        except KeyboardInterrupt: 
            self.stop(True)


    def export_log(self, output_path: str) -> None:
        """
        Writes driving_dataframe to log file and csv file for postprocessing. 

        Args:
            output_path (str): Path to save csv file to
        """
        print(self.driving_dataframe)
        logging.info("\n" + self.driving_dataframe.to_string(index=False))
        self.driving_dataframe.to_csv(output_path, mode='a', na_rep='0', index=False, header=not os.path.exists(output_path))
