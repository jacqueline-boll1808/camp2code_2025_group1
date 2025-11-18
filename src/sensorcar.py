from src.soniccar import *
from helpers.basisklassen import Infrared
import pandas as pd
import numpy as np

class SensorCar(SonicCar):

    PATTERN_DICT = {"line": [[1,1,1,1,1], [0,1,1,1,0], [0,0,1,0,0]],
                    "right": [[0,1,1,1,1], [0,0,1,1,1], [0,0,0,1,1], [0,0,0,0,1]],
                    "left": [[1,1,1,1,0], [1,1,1,0,0], [1,1,0,0,0], [1,0,0,0,0]],
                    "background": [[0,0,0,0,0]]}

    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90, references: list = [300, 300, 300, 300, 300]) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle)
        self.driving_dataframe = pd.DataFrame(columns=["timestamp", "speed", "steering_angle", "direction", "distance", "references"])
        self.__infrared = Infrared()
        self.__infrared.cali_references()
    

    def collect_data(self) ->None:
        """Write collected data to DataFrame for postprocessing
        """
        date_time = datetime.now()
        date_time_string = date_time.strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time_string}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {self.distance}")
        self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction, self.distance, self.__infrared.read_analog()]

    def drive_mode_5(self) ->None:
        """
        Fahrmodus 5 - Linienfahrt:
        Folgen einer Linie bis zum Ende, dann Stopp.
        """
        print("-> drive_mode_5() called")
        
        try:
            while True:
                meas = self.__infrared.read_digital()
                print(meas)
                if meas in SensorCar.PATTERN_DICT["line"]:
                    self.drive(self.angles_dict["straight"],20)
                    print("straight")
                    print(meas)
                elif meas in SensorCar.PATTERN_DICT["left"]:
                    self.drive(45, 20)
                    print("left")
                    print(meas)
                elif meas in SensorCar.PATTERN_DICT["right"]:
                    self.drive(135,20)
                    print("right")
                    print(meas)
                if meas in SensorCar.PATTERN_DICT["background"]:
                    self.stop()
                    print(meas)
                    break
                              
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
