from src.soniccar import *
from helpers.basisklassen import Infrared
import pandas as pd
import numpy as np

class SensorCar(SonicCar):
    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90, references: list = [300, 300, 300, 300, 300]) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle)
        self.driving_dataframe = pd.DataFrame(columns=["timestamp", "speed", "steering_angle", "direction", "distance", "references"])
        self.__infrared = Infrared()
        self.calibrate_infrared()

    @property
    def references(self) ->list:
        return self.__infrared._references
    
    def calibrate_infrared(self) ->None:
        """Read sensor inputs for background and for line and save as attribute.
        """
        input('Place on background:')
        self.__background = self.__infrared.get_average(100)
        print('measured background:', self.__background)
        input('Place on line:')
        self.__line = self.__infrared.get_average(100)
        print('measured line:', self.__line)
        self.__infrared._references = (np.array(self.__line) + np.array(self.__background)) / 2
        print('Reference:', self.__infrared._references)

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
                compare_list = np.subtract(self.__infrared.get_average(10), self.__line)
                print(compare_list)
                if abs(compare_list[2]) <= 1: # middle sensor is on the line, go straight
                    self.drive(super().angles_dict["straight"],30)
                elif compare_list[3] < -15:
                    angle = super().angles_dict["straight"]+45*compare_list[3]*0.1
                    self.drive(super().angles_dict["right"], 30)
                elif compare_list[1] < -15:
                    angle = super().angles_dict["straight"]-45*compare_list[3]*0.1
                    self.drive(super().angles_dict["left"],30)
                
                compare_background = np.subtract(self.__infrared.get_average(10), self.__background)
                print(f"Background Check: {compare_background}")
                if (all(i >= 5 for i in compare_background) and all(i <= 50 for i in compare_background)) or (all(i <= -5 for i in compare_background) and all(i >= -50 for i in compare_background)):
                    self.stop()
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
