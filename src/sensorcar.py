from src.soniccar import *
from helpers.basisklassen import Infrared
import pandas as pd
import numpy as np

"""
Class to implement driving functions with ultrasonic sensors and infrared sensors
"""
class SensorCar(SonicCar):
    """
        Class to set up driving functions with ultrasonic sensor and logging. Subclass of SonicCar

        Attributes:
            __front_wheels (FrontWheels): Object to set steering angle of Frontwheels
            __back_wheels (BackWheels): Object to set speed of Backwheels
            __angles_dict (dict): Dictionary with steering angles for left, right and straight driving
            __speed (int): Speed for Backwheels
            driving_dataframe (DataFrame): DataFrame to write logged data to
            stop_requested (bool): Bool to decide if stop is end of driving mode or stop is part of driving mode
            _SonicCar__ultrasonic (Ultrasonic): Object to access ultrasonic sensors
            __infrared (Infrared): Object to access infrared sensors

        Methods:
            drive (angle: int = None, speed: int = None): Sets steering angle and speed to angle and speed
            stop (end: bool): Sets wheel speed to 0 and steering angle to 90, sets stop_requested to end
            should_stop (): Returns stop_requested
            safe_sleep (duration): sleep for duration while listening to the state of stop_requested
            collect_data (): Logs driving data to driving_dataframe
            cali_references (): Sets reference for infrared sensors
            read_digital (): returns list of 0 and 1 for each sensor depending on if line was recognized
            drive_mode_1 (): Starts drive mode 1
            drive_mode_2 (): Starts drive mode 2
            drive_mode_3 (): Starts drive mode 3
            drive_mode_4 (): Starts drive mode 4
            drive_mode_5 (): Starts drive mode 5
            drive_mode_6 (): Starts drive mode 6
            drive_mode_7 (): Starts drive mode 7
            export_log (output_path: str): Exports driving_dataframe for postprocessing
            
        Properties:
            steering_angle (int): Set/Get steering_angle of Frontwheels
            speed (int): Set/Get speed of Backwheels
            direction (int): Get direction of Backwheels 
            angles_dict (dict): Get dictionary with angles for driving left, right and straight
            distance (int): Get distance measured by ultrasonic sensors in cm
    """
    BACKGROUND_THRESHOLD = 0.9

    PATTERN_DICT_5 = {"reverse_l": [[1,1,0,0,0]],
                    "45": [[1,0,0,0,0]],
                    "60": [[0,1,0,0,0]],
                    "90": [[0,0,1,0,0]],
                    "120": [[0,0,0,1,0]],
                    "135": [[0,0,0,0,1]],
                    "reverse_r": [[0,0,0,1,1]],
                    "stop": [[0,0,0,0,0]]}

    PATTERN_DICT_6 = {"reverse_l": [[1,0,0,0,0]],
                    "45": [[0,1,0,0,0]],
                    "90": [[0,0,1,0,0]],
                    "135": [[0,0,0,1,0]],
                    "reverse_r": [[0,0,0,0,1]],
                    "stop": [[0,0,0,0,0]]}

    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90, speed: int = 0, references: list = [300, 300, 300, 300, 300]) -> None:
        """
        Constructs attributes for SensorCar. Uses __init__() of SonicCar.

        Args:
            turning_offset (int, optional): Turning offset as angle for steering angle. Defaults to 0.
            forward_A (int, optional): Sets direction of left backwheel. Defaults to 0.
            forward_B (int, optional): Sets direction of right backwheel. Defaults to 0.
            steering_angle (int, optional): Sets initial steering angle for frontwheels. Defaults to 90.
            speed (int, optional): Sets initial speed for backwheels. Defaults to 0.
        """
        super().__init__(turning_offset, forward_A, forward_B, steering_angle, speed)
        self.driving_dataframe = pd.DataFrame(columns=["timestamp", "speed", "steering_angle", "direction", "distance", "references"])
        self.__infrared = Infrared(references=references)
        self.cali_references()

    def cali_references(self) -> None:
        """
        Recording the reference for infrared sensors
        """
        input('Place on background:')
        background = self.__infrared.get_average(100)
        print('measured background:', background)
        # input('Place on line:')
        # line = self.__infrared.get_average(100)
        # print('measured line:', line)
        # print('calculated percentages on line:', np.array(line) / np.array(background))
        self._references = np.array(background)
        print('Reference:', self._references)
    
    def read_digital(self) -> list:
        """
        Reads the value of the infrared module as digital.

        Returns:
            list: List of digitized measurement of the sensors using the reference as threshold.
        """
        percentages = np.array(self.__infrared.read_analog() / self._references)
        min_index = percentages.argmin()
        digital = [0,0,0,0,0]
        if percentages[min_index] < self.BACKGROUND_THRESHOLD:
            digital[min_index] = 1
        return digital

    def collect_data(self) ->None:
        """
        Write collected data to DataFrame for postprocessing
        """
        date_time = datetime.now()
        date_time_string = date_time.strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time_string}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {self.distance}")
        self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction, self.distance, self.read_digital()]

    def drive_mode_5(self, pattern_dict:dict = PATTERN_DICT_5) ->None:
        """
        Fahrmodus 5 - Linienfahrt:
        Folgen einer Linie bis zum Ende, dann Stopp.
        """
        print("-> drive_mode_5() called")
        background = True
        cnt_background = 0
        try:
            while background:
                meas = self.read_digital()
                print(meas)
                if meas in pattern_dict["stop"]:
                        if cnt_background == 5:
                            self.stop(True)
                            background = False
                        else:
                            cnt_background += 1
                elif meas in pattern_dict["reverse_l"]:
                        self.drive(135,-30)
                        cnt_background = 0
                elif meas in pattern_dict["reverse_r"]:
                        self.drive(45,-30)
                        cnt_background = 0
                else:
                    for key in pattern_dict:
                        if meas in pattern_dict[key]:
                            angle = int(key)
                            self.drive(angle,30)
                            cnt_background = 0
                            break
                              
        except KeyboardInterrupt:
            self.stop(True)


    def drive_mode_6(self) -> None:
        """
        Fahrmodus 6 - Erweiterete Linienfahrt:
        Folgen einer Linie mit Kurvenradius kleiner dem maximalen Radius.
        """
        print("-> drive_mode_6() called")
        self.drive_mode_5(self.PATTERN_DICT_6)

    def drive_mode_7(self) -> None:
        """
        Fahrmodus 7 - Erweiterte Linienfahrt bis Hindernis:
        Folgen einer Linie bis ein Hindernis erkannt wird.
        """
        print("-> drive_mode_7() called")
        try:
            while True:
                pass
        except KeyboardInterrupt:
            self.stop(True)
