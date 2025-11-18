from src.soniccar import *
from helpers.basisklassen import Infrared
import pandas as pd
import numpy as np

class SensorCar(SonicCar):
    BACKGROUND_THRESHOLD = 0.9

    PATTERN_DICT = {"45": [[1,0,0,0,0]],
                    "60": [[1,1,0,0,0] , [0,1,0,0,0]],
                    "70": [[1,1,1,0,0], [0,1,1,0,0]],
                    "80": [[1,1,1,1,0]],
                    "90": [[1,1,1,1,1], [0,1,1,1,0], [0,0,1,0,0]],
                    "100": [[0,1,1,1,1]],
                    "110": [[0,0,1,1,1], [0,0,1,1,0]],
                    "120": [[0,0,0,1,1], [0,0,0,1,0]],
                    "135": [[0,0,0,0,1]],
                    "stop": [[0,0,0,0,0]]}

    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90, references: list = [300, 300, 300, 300, 300]) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle)
        self.driving_dataframe = pd.DataFrame(columns=["timestamp", "speed", "steering_angle", "direction", "distance", "references"])
        self.__infrared = Infrared()
        self.cali_references()

    def cali_references(self) -> None:
        """Recording the reference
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
        """Reads the value of the infrared module as digital.

        Returns:
            [list]: List of digitized measurement of the sensors using the reference as threshold.
        """
        percentages = np.array(self.__infrared.read_analog() / self._references)
        min_index = percentages.argmin()
        digital = [0,0,0,0,0]
        if percentages[min_index] < self.BACKGROUND_THRESHOLD:
            digital[min_index] = 1
        return digital

    def collect_data(self) ->None:
        """Write collected data to DataFrame for postprocessing
        """
        date_time = datetime.now()
        date_time_string = date_time.strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time_string}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {self.distance}")
        self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction, self.distance, self.read_digital()]

    def drive_mode_5(self) ->None:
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
                if meas in SensorCar.PATTERN_DICT["stop"]:
                        if cnt_background == 5:
                            self.stop()
                            background = False
                        else:
                            cnt_background += 1
                else:
                    for key in SensorCar.PATTERN_DICT:
                        if meas in SensorCar.PATTERN_DICT[key]:
                            angle = int(key)
                            self.drive(angle,30)
                            cnt_background = 0
                            break
                # if meas in SensorCar.PATTERN_DICT["90"]:
                #     self.drive(self.angles_dict["straight"],20)
                #     print("straight")
                # elif meas in SensorCar.PATTERN_DICT["45"]:
                #     self.drive(45, 20)
                #     print("left")
                # elif meas in SensorCar.PATTERN_DICT["135"]:
                #     self.drive(135,20)
                #     print("right")
                # if meas in SensorCar.PATTERN_DICT["stop"]:
                #     self.stop()
                #     break
                              
        except KeyboardInterrupt:
            self.stop()


    def drive_mode_6(self) -> None:
        """
        Fahrmodus 6 - Erweiterete Linienfahrt:
        Folgen einer Linie mit Kurvenradius kleiner dem maximalen Radius.
        """
        print("-> drive_mode_6() called")
        try:
            while True:
                pass
        except KeyboardInterrupt:
            self.stop()

    def drive_mode_7(self) -> None:
        """
        Fahrmodus 7 - Erweiterte Linienfahrt bis Hindernis:
        Folgen einer Linie bis ein Hindernis erkannt wird.
        """
        print("-> drive_mode_6() called")
        try:
            while True:
                pass
        except KeyboardInterrupt:
            self.stop()
