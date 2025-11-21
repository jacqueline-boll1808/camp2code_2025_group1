"""
    Information: class for driving functions with infrared and ultrasonic sensors phase 1
    File name: sensorcar.py
    Author: Christian Bauer, Jacqueline Boll, Patrick Nardone, Michael Dornseifer
    Date created: 2025-11-11
    Date last modified: 2025-11-21
    Python Version: 3.7
    Usage: call python3 dash_app.py or python3 main.py
"""
import math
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
            __references_high (np.array): Infrared sensor reference for background
            references_low (np.array): Infrared sensor reference for black area
            __background_threshold (float): Threshold as percentage over which sensor values are classified as background 
            __steering_multiplier (float): Factor to compute steering angle from sensor values
            
        Methods:
            drive (angle: int = None, speed: int = None): Sets steering angle and speed to angle and speed
            stop (end: bool): Sets wheel speed to 0 and steering angle to 90, sets stop_requested to end
            should_stop (): Returns stop_requested
            safe_sleep (duration): sleep for duration while listening to the state of stop_requested
            collect_data (): Logs driving data to driving_dataframe
            cali_references (): Sets reference for infrared sensors
            calculate_steering_angle (): returns a steering angle depending on which infrared sensors recognized the line
            has_default_references (): returns True/False depending on if the object still has default references [300,300,300,300,300] for infrared sensors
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
            references (list): Get/Set the references set for the infrared sensors
    """
    SUBINDEX_FACTOR = 1.2       #factor to be used while calculating the subindex to get a smooth transition between indexes
    
    def __init__(self,
                 turning_offset:int = 0,
                 forward_A:int = 0, 
                 forward_B:int = 0, 
                 steering_angle:int = 90, 
                 speed: int = 0, 
                 references_high: list = [300, 300, 300, 300, 300], 
                 references_low: list = [0, 0, 0, 0, 0], 
                 background_threshold: float = 0.85, 
                 steering_multiplier:float = 1.2) -> None:
        """
        Constructs attributes for SensorCar. Uses __init__() of SonicCar.

        Args:
            turning_offset (int, optional): Turning offset as angle for steering angle. Defaults to 0.
            forward_A (int, optional): Sets direction of left backwheel. Defaults to 0.
            forward_B (int, optional): Sets direction of right backwheel. Defaults to 0.
            steering_angle (int, optional): Sets initial steering angle for frontwheels. Defaults to 90.
            speed (int, optional): Sets initial speed for backwheels. Defaults to 0.
            references_high (list): Infrared sensor reference for background
            references_low (list): Infrared sensor reference for black area
            background_threshold (float): Threshold as percentage over which sensor values are classified as background 
            steering_multiplier (float): Factor to compute steering angle from sensor values
        """
        super().__init__(turning_offset, forward_A, forward_B, steering_angle, speed)
        self.driving_dataframe = pd.DataFrame(columns=["timestamp", "speed", "steering_angle", "direction", "distance", "references"])
        self.__infrared = Infrared()
        self.__references_high = np.array(references_high)
        self.references_low = np.array(references_low)
        self.__background_threshold = background_threshold
        self.__steering_multiplier = steering_multiplier
        self.__percentages = [0,0,0,0,0]

    
    def cali_references(self) -> None:
        """
        Recording the reference for infrared sensors
        """
        input('Place on bright background:')
        background = self.__infrared.get_average(100)
        self.__references_high = background
        #self.__references_high = np.array(background)
        input('Place on a solid black area:')
        black_area = self.__infrared.get_average(100)
        self.references_low = black_area
        #self.references_low = np.array(black_area)
        print('Reference high:', self.__references_high)
        print('Reference low:', self.references_low)
    

    def _run_mode_after_calibration(self, mode: str)->None:
        """
        Method to call after calibration to run modes 5 to 7

        Args:
            mode (str): Mode to call
        """
        if mode == 'mode5':
            self.drive_mode_5(turn=False)
        elif mode == 'mode6':
            self.drive_mode_6()
        elif mode == 'mode7':
            self.drive_mode_7()

    @property
    def references_high(self) ->list:
        """
        Returns list of reference values for infrared sensors for background 

        Returns:
            list: list of reference values for background
        """
        return self.__references_high.tolist()
    
    # Setter references
    @references_high.setter
    def references_high(self, references_high: np.array)->None:
        """
        Sets reference values for infrared sensors for background

        Args:
            references_high (np.array):background references
        """
        self.__references_high = references_high
    
    def has_default_references(self) -> bool:
        """
        Returns true if background references still have default values

        Returns:
            bool: True if default, False if not
        """
        return self.__references_high.tolist() == [300, 300, 300, 300, 300]


    def calculate_steering_angle(self) -> int:
        """Reads the value of the infrared and calcluates a smooth steering angle

        Returns:
            [int]: integer of the desired steering angle
        """
        self.__percentages = np.array((self.__infrared.read_analog() - self.references_low) /
                                      (self.__references_high - self.references_low))
        index = self.__percentages.argmin()    #get index of sensor with minimum value
        sub_index = 0                   #offset to add or substract from index
        if 0 < index < 4:               #only calculate sub-index, if none of the corner sensors is the index
            if self.__percentages[index-1] < self.__percentages[index+1]:
                sub_index = -(1-self.__percentages[index-1])*self.SUBINDEX_FACTOR
            elif self.__percentages[index-1] > self.__percentages[index+1]:
                sub_index = (1-self.__percentages[index+1])*self.SUBINDEX_FACTOR
        elif index == 0:
            sub_index = (1-self.__percentages[1])*self.SUBINDEX_FACTOR
        elif index == 4:
            sub_index = (1-self.__percentages[3])*self.SUBINDEX_FACTOR

        analog_index = sub_index+index

        steering_angle_tmp = (analog_index/4)*90 - 45       #angles between 0° - 90° possible; substract -45 to get angles between -45° and +45°
        steering_angle_multiplied = steering_angle_tmp*self.__steering_multiplier + 90 #multiplied by STEERING_MULTIPLIER, added 90° as this is a stright ride
        steering_angle = round(steering_angle_multiplied)

        #make sure, we don't exeed the boundaries of 45° min, 135° max
        if steering_angle < 45:
            steering_angle = 45
        elif steering_angle > 135:
            steering_angle = 135
        
        
        # print(index, sub_index+index, steering_angle, self.__percentages)

        if self.__percentages[index] > self.__background_threshold:
            steering_angle = -1

        return steering_angle

    def collect_data(self) ->None:
        """
        Write collected data to DataFrame for postprocessing
        """
        try: 
            date_time = datetime.now()
            date_time_string = date_time.strftime("%Y-%d-%m %H:%M:%S.%f")
            rounded_percentages = [0.0,0.0,0.0,0.0,0.0]
            for i in range(len(self.__percentages)):
                rounded_percentages[i] = round(self.__percentages[i],2)

            print(f"{date_time_string}: {rounded_percentages} angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {self.distance}")
            self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction, self.distance, self.steering_angle]
        except:
            super().collect_data()

    def drive_mode_5(self, turn:bool = False, stop_distance:int = 0) ->None:
        """
        Fahrmodus 5 - Linienfahrt:
        Folgen einer Linie bis zum Ende, dann Stopp.
        """
        print("-> drive_mode_5() called")
        print(f"turn: {turn} stop_distance: {stop_distance}cm")
        self.stop_requested = False
        cnt_background = 0

        if self.has_default_references():
            # Kalibrierung noch nicht durchgeführt → Abbruch und Dash-Button-Kalibrierung starten
            print("Kalibrierung erforderlich! Bitte über Dash-Button durchführen.")
            return

        try:
            while not self.should_stop():
                angle = self.calculate_steering_angle()

                if 0 < self.distance < stop_distance:
                    self.stop(True)
                elif angle == -1:
                        if cnt_background == 5:
                            self.stop(True)
                            break
                        else:
                            cnt_background += 1
                elif angle < 50 and turn == True and not self.should_stop():
                        print("trying to make a LEFT turn")

                        self.drive(90,30)
                        self.safe_sleep(1)
                        
                        i = 0
                        while i < 2 and not self.should_stop():
                            self.drive(45,30)
                            self.safe_sleep(0.2)

                            self.drive(135,-30)
                            self.safe_sleep(0.2)

                            # self.drive(90,-30)
                            # self.safe_sleep(0.2)

                            i += 1

                        self.drive(90,-30)
                        self.safe_sleep(1)                  

                        self.stop(False)
                        cnt_background = 0
                elif angle > 130 and turn == True and not self.should_stop():
                        print("trying to make a RIGHT turn")
                        self.drive(90,30)
                        self.safe_sleep(1)
                        
                        i = 0
                        while i < 2 and not self.should_stop():
                            self.drive(135,30)
                            self.safe_sleep(0.2)

                            self.drive(45,-30)
                            self.safe_sleep(0.2)

                            # self.drive(90,-30)
                            # self.safe_sleep(0.2)

                            i += 1

                        self.drive(90,-30)
                        self.safe_sleep(1)
                    
                        self.stop(False)
                        cnt_background = 0
                elif not self.should_stop():
                    self.drive(angle,30)
                    cnt_background = 0
            self.stop(True)
        except KeyboardInterrupt:
            self.stop(True)

    def drive_mode_6(self) -> None:
        """
        Fahrmodus 6 - Erweiterete Linienfahrt:
        Folgen einer Linie mit Kurvenradius kleiner dem maximalen Radius.
        """
        self.stop_requested = False
        print("-> drive_mode_6() called")
        self.drive_mode_5(True)
        self.stop(True)

    def drive_mode_7(self,  min_distance) -> None:
        """
        Fahrmodus 7 - Erweiterte Linienfahrt bis Hindernis:
        Folgen einer Linie bis ein Hindernis erkannt wird.
        """
        print("-> drive_mode_7() called")
        self.drive_mode_5(True, min_distance)
