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
    BACKGROUND_THRESHOLD = 0.9  #percentage above a sensor value is considered as background (and not a line)
    SUBINDEX_FACTOR = 1.2       #factor to be used while calculating the subindex to get a smooth transition between indexes
    STEERING_MULTIPLIER = 1.3      #steering angle (realtive to straigt ride) will be powered by this number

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
        self.__infrared = Infrared()
        self._references = np.array(references)

        # ---- Neue Attribute für Kalibrierung ----
        self._cali_in_progress = False
        self._cali_step = 0
        self._background_ref = None
        self._line_ref = None

    # def cali_references(self) -> None:
    #     """
    #     Recording the reference for infrared sensors
    #     """
    #     input('Place on background:')
    #     background = self.__infrared.get_average(100)
    #     print('measured background:', background)
    #     input('Place on line:')
    #     # line = self.__infrared.get_average(100)
    #     # print('measured line:', line)
    #     # print('calculated percentages on line:', np.array(line) / np.array(background))
    #     self._references = np.array(background)
    #     print('Reference:', self._references)
    

    def cali_references(self, mode_after=None):
        """
        Kalibrierung der IR-Sensoren über Dash-Bestätigungsbutton.
        Jeder Aufruf entspricht einem Klick auf 'Bestätigen'.
        """
        if not self._cali_in_progress:
            # Kalibrierung starten
            self._cali_in_progress = True
            self._cali_step = 0
            return "Auto auf Boden stellen und 'Bestätigen' klicken."

        if self._cali_step == 0:
            # Boden messen
            self._background_ref = self.__infrared.get_average(100)
            self._cali_step = 1
            return f"Boden gemessen: {self._background_ref}. Auto auf Linie stellen und 'Bestätigen' klicken."

        elif self._cali_step == 1:
            # Linie messen (optional)
            self._line_ref = self.__infrared.get_average(100)
            # Referenzen setzen (hier nehmen wir nur Boden)
            self._references = np.array(self._background_ref)
            self._cali_in_progress = False
            self._cali_step = 0

            msg = "Kalibrierung abgeschlossen."
            if mode_after:
                # Direkt Mode starten
                threading.Thread(target=self._run_mode_after_calibration, args=(mode_after,), daemon=True).start()
                msg += f" Starte {mode_after}."
            return msg


    def _run_mode_after_calibration(self, mode):
        if mode == 'mode5':
            self.drive_mode_5(turn=False)
        elif mode == 'mode6':
            self.drive_mode_6()

    @property
    def references(self):
        return self._references.tolist()
    
    def has_default_references(self):
        return self._references.tolist() == [300, 300, 300, 300, 300]

    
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
        """
        Write collected data to DataFrame for postprocessing
        """
        date_time = datetime.now()
        date_time_string = date_time.strftime("%Y-%d-%m %H:%M:%S")
        print(f"{date_time_string}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {self.distance}")
        self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction, self.distance, self.steering_angle]

    # def drive_mode_5(self, turn:bool = False) ->None:
    #     """
    #     Fahrmodus 5 - Linienfahrt:
    #     Folgen einer Linie bis zum Ende, dann Stopp.
    #     """
    #     print("-> drive_mode_5() called")
    #     print(f"turn={turn}")
    #     self.stop_requested = False
    #     cnt_background = 0
    #     if self.has_default_references():
    #             self.cali_references()
    #             #calibrated_references = self.references
    #     try:
    #         while not self.should_stop():
    #             angle = self.calculate_steering_angle()

    #             if angle == -1:
    #                     if cnt_background == 5:
    #                         self.stop(True)
    #                         break
    #                     else:
    #                         cnt_background += 1
    #             elif angle < 46 and turn == True:
    #                     #do a 3-point left turn
    #                     self.drive(90,30)
    #                     time.sleep(0.7)

    #                     self.drive(45,30)
    #                     time.sleep(0.7)

    #                     self.drive(135,-30)
    #                     time.sleep(1.5)
                        
    #                     self.stop(True)
    #                     cnt_background = 0
    #             elif angle > 134 and turn == True:
    #                     #do a 3-point right turn
    #                     self.drive(90,30)
    #                     time.sleep(0.7)

    #                     self.drive(135,30)
    #                     time.sleep(0.7)

    #                     self.drive(45,-30)
    #                     time.sleep(1.5)

    #                     self.stop(True)
    #                     cnt_background = 0
    #             else:
    #                 self.drive(angle,30)
    #                 cnt_background = 0
                              
    #     except KeyboardInterrupt:
    #         self.stop(True)

    def drive_mode_5(self, turn: bool = False) -> None:
        print("-> drive_mode_5() called")
        self.stop_requested = False
        cnt_background = 0

        if self.has_default_references():
            # Kalibrierung noch nicht durchgeführt → Abbruch und Dash-Button-Kalibrierung starten
            print("Kalibrierung erforderlich! Bitte über Dash-Button durchführen.")
            return

        try:
            while not self.should_stop():
                angle = self.calculate_steering_angle()
                if angle == -1:
                    if cnt_background == 5:
                        self.stop(True)
                        break
                    else:
                        cnt_background += 1
                elif angle < 46 and turn:
                    # 3-Punkt Links
                    self.drive(90,30)
                    time.sleep(0.7)
                    self.drive(45,30)
                    time.sleep(0.7)
                    self.drive(135,-30)
                    time.sleep(1.5)
                    self.stop(True)
                    cnt_background = 0
                elif angle > 134 and turn:
                    # 3-Punkt Rechts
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
        self.stop_requested = False
        print("-> drive_mode_6() called")
        self.drive_mode_5(True)
        self.stop(True)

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
