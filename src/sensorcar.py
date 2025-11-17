from src.soniccar import *
from helpers.basisklassen import Infrared
import pandas as pd
import numpy as np

class SensorCar(SonicCar):
    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90, references: list = [300, 300, 300, 300, 300]) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle)
        self.driving_dataframe = pd.DataFrame(columns=["timestamp", "speed", "steering_angle", "direction", "distance", "references"])
        self.__infrared = Infrared()
        self.__infrared.cali_references()
        #self.calibrate_infrared()

    # @property
    # def references(self) ->list:
    #     return self.__infrared._references
    
    # def calibrate_infrared(self) ->None:
    #     """Read sensor inputs for background and for line and save as attribute.
    #     """
    #     input('Place on background:')
    #     self.__background = self.__infrared.get_average(100)
    #     print('measured background:', self.__background)
    #     input('Place on line:')
    #     self.__line = self.__infrared.get_average(100)
    #     print('measured line:', self.__line)
    #     self.__infrared._references = (np.array(self.__line) + np.array(self.__background)) / 2
    #     print('Reference:', self.__infrared._references)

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

        pattern_straight = [1,1,1,1,1]
        pattern_straight_right = [0,0,1,1,0]
        pattern_right = [0,0,0,1,0]
        pattern_right_farright = [0,0,0,1,1]
        pattern_farright = [0,0,0,0,1]
        pattern_straight_left = [0,1,1,0,0]
        pattern_left = [0,1,0,0,0]
        pattern_left_farleft = [1,1,0,0,0]
        pattern_farleft = [1,0,0,0,0]
        pattern_stop = [0,0,0,0,0]
        try:
            while True:
                meas = self.__infrared.read_digital()
                print(meas)
                if meas[2] == 1:
                    self.drive(self.angles_dict["straight"],20)
                    print("straight")
                    print(meas)
                elif meas[3] == 0 or meas[4] == 0:
                    self.drive(60, 20)
                    print("left")
                    print(meas)
                elif meas[0] == 0 or meas[1] == 0:
                    self.drive(100,20)
                    print("right")
                    print(meas)
                # elif meas == pattern_farright:
                #     self.drive(self.angles_dict,30)
                #     print(meas)
                # elif meas == pattern_straight_left:
                #     self.drive(80,30)
                #     print(meas)
                # elif meas == pattern_left:
                #     self.drive(70,30)
                #     print(meas)
                # elif meas == pattern_left_farleft:
                #     self.drive(60,30)
                #     print(meas)
                # elif meas == pattern_farleft:
                #     self.drive(self.angles_dict["left"],30)
                #     print(meas)
                if meas == pattern_stop:
                    self.stop()
                    print(meas)
                    break
                # compare_list = np.subtract(self.__infrared.get_average(10), self.__line)
                # print(compare_list)
                # if abs(compare_list[2]) <= 1: # middle sensor is on the line, go straight
                #     self.drive(super().angles_dict["straight"],30)
                # elif compare_list[3] < -15:
                #     angle = super().angles_dict["straight"]+45*compare_list[3]*0.1
                #     self.drive(super().angles_dict["right"], 30)
                # elif compare_list[1] < -15:
                #     angle = super().angles_dict["straight"]-45*compare_list[3]*0.1
                #     self.drive(super().angles_dict["left"],30)
                
                # compare_background = np.subtract(self.__infrared.get_average(10), self.__background)
                # print(f"Background Check: {compare_background}")
                # if (all(i >= 5 for i in compare_background) and all(i <= 50 for i in compare_background)) or (all(i <= -5 for i in compare_background) and all(i >= -50 for i in compare_background)):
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
