import math
from src.soniccar import *
from helpers.basisklassen import Infrared
import pandas as pd
import numpy as np

class SensorCar(SonicCar):
    BACKGROUND_THRESHOLD = 0.9  #percentage above a sensor value is considered as background (and not a line)
    SUBINDEX_FACTOR = 1.2       #factor to be used while calculating the subindex to get a smooth transition between indexes
    STEERING_MULTIPLIER = 1.3      #steering angle (realtive to straigt ride) will be powered by this number

    PATTERN_DICT_5 = {"turn_l": [[1,1,0,0,0]],
                    "45": [[1,0,0,0,0]],
                    "60": [[0,1,0,0,0]],
                    "90": [[0,0,1,0,0]],
                    "120": [[0,0,0,1,0]],
                    "135": [[0,0,0,0,1]],
                    "turn_r": [[0,0,0,1,1]],
                    "stop": [[0,0,0,0,0]]}

    PATTERN_DICT_6 = {"turn_l": [[1,0,0,0,0]],
                    "45": [[0,1,0,0,0]],
                    "90": [[0,0,1,0,0]],
                    "135": [[0,0,0,1,0]],
                    "turn_r": [[0,0,0,0,1]],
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

    def calculate_steering_angle(self) -> int:
        """Reads the value of the infrared and calcluates a smooth steering angle

        Returns:
            [int]: integer of the desired steering angle
        """
        percentages = np.array(self.__infrared.read_analog() / self._references)
        index = percentages.argmin()    #get index of sensor with minimum value
        sub_index = 0                   #offset to add or substract from index
        if 0 < index < 4:               #only calculate sub-index, if none of the corner sensors is the index
            if percentages[index-1] < percentages[index+1]:
                sub_index = -(1-percentages[index-1])*self.SUBINDEX_FACTOR
            elif percentages[index-1] > percentages[index+1]:
                sub_index = (1-percentages[index+1])*self.SUBINDEX_FACTOR
        elif index == 0:
            sub_index = (1-percentages[1])*self.SUBINDEX_FACTOR
        elif index == 4:
            sub_index = (1-percentages[3])*self.SUBINDEX_FACTOR

        analog_index = sub_index+index

        steering_angle_tmp = (analog_index/4)*90 - 45       #angles between 0° - 90° possible; substract -45 to get angles between -45° and +45°
        steering_angle_multiplied = steering_angle_tmp*self.STEERING_MULTIPLIER + 90 #multiplied by STEERING_MULTIPLIER, added 90° as this is a stright ride
        steering_angle = round(steering_angle_multiplied)

        #make sure, we don't exeed the boundaries of 45° min, 135° max
        if steering_angle < 45:
            steering_angle = 45
        elif steering_angle > 135:
            steering_angle = 135
        
        
        # print(index, sub_index+index, steering_angle, percentages)

        if percentages[index] > self.BACKGROUND_THRESHOLD:
            steering_angle = -1

        return steering_angle

    def collect_data(self) ->None:
        """Write collected data to DataFrame for postprocessing
        """
        date_time = datetime.now()
        date_time_string = date_time.strftime("%Y-%d-%m %H:%M:%S")
        print(f"{date_time_string}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {self.distance}")
        self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction, self.distance, self.steering_angle]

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
                angle = self.calculate_steering_angle()

                if angle == -1:
                        if cnt_background == 5:
                            self.stop(True)
                            background = False
                        else:
                            cnt_background += 1
                elif angle < 46:
                        #do a 3-point left turn
                        self.drive(90,30)
                        time.sleep(0.7)

                        self.drive(45,30)
                        time.sleep(0.7)

                        self.drive(135,-30)
                        time.sleep(1.5)
                        
                        self.stop(True)
                        cnt_background = 0
                elif angle > 134:
                        #do a 3-point right turn
                        self.drive(90,30)
                        time.sleep(0.7)

                        self.drive(135,30)
                        time.sleep(0.7)

                        self.drive(45,-30)
                        time.sleep(1.5)

                        self.stop(True)
                        cnt_background = 0
                else:
                    self.drive(angle,30)
                    cnt_background = 0
                              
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
        print("-> drive_mode_6() called")
        try:
            while True:
                pass
        except KeyboardInterrupt:
            self.stop(True)
