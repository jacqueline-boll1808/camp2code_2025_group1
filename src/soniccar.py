"""
    Information: class for driving functions with ultrasonic sensors phase 1
    File name: soniccar.py
    Author: Christian Bauer, Jacqueline Boll, Patrick Nardone, Michael Dornseifer
    Date created: 2025-11-11
    Date last modified: 2025-11-21
    Python Version: 3.7
    Usage: call python3 dash_app.py or python3 main.py
"""
import sys
import random
import time
from datetime import datetime
import pandas as pd
from src.basecar import BaseCar
from helpers.basisklassen import Ultrasonic

class SonicCar(BaseCar):
    """
        Class to set up driving functions with ultrasonic sensor and logging. Subclass of BaseCar

        Attributes:
            __front_wheels (FrontWheels): Object to set steering angle of Frontwheels
            __back_wheels (BackWheels): Object to set speed of Backwheels
            __angles_dict (dict): Dictionary with steering angles for left, right and straight driving
            __speed (int): Speed for Backwheels
            driving_dataframe (DataFrame): DataFrame to write logged data to
            stop_requested (bool): Bool to decide if stop is end of driving mode or stop is part of driving mode
            _SonicCar__ultrasonic (Ultrasonic): Object to access ultrasonic sensors

        Methods:
            drive (angle: int = None, speed: int = None): Sets steering angle and speed to angle and speed
            stop (end: bool): Sets wheel speed to 0 and steering angle to 90, sets stop_requested to end
            should_stop (): Returns stop_requested
            safe_sleep (duration): sleep for duration while listening to the state of stop_requested
            collect_data (): Logs driving data to driving_dataframe
            drive_mode_1 (): Starts drive mode 1
            drive_mode_2 (): Starts drive mode 2
            drive_mode_3 (): Starts drive mode 3
            drive_mode_4 (): Starts drive mode 4
            export_log (output_path: str): Exports driving_dataframe for postprocessing
            
        Properties:
            steering_angle (int): Set/Get steering_angle of Frontwheels
            speed (int): Set/Get speed of Backwheels
            direction (int): Get direction of Backwheels 
            angles_dict (dict): Get dictionary with angles for driving left, right and straight
            distance (int): Get distance measured by ultrasonic sensors in cm
    """
    SENSOR_SLEEP = 0.06

    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90, speed: int = 0) -> None:
        """
        Constructs attributes for SonicCar. Uses __init__() of BaseCar.

        Args:
            turning_offset (int, optional): Turning offset as angle for steering angle. Defaults to 0.
            forward_A (int, optional): Sets direction of left backwheel. Defaults to 0.
            forward_B (int, optional): Sets direction of right backwheel. Defaults to 0.
            steering_angle (int, optional): Sets initial steering angle for frontwheels. Defaults to 90.
            speed (int, optional): Sets initial speed for backwheels. Defaults to 0.
        """
        super().__init__(turning_offset, forward_A, forward_B, steering_angle, speed)
        self._SonicCar__ultrasonic = Ultrasonic()
        self.driving_dataframe = pd.DataFrame(columns=["timestamp","speed","steering_angle","direction","distance"])

    @property
    def distance(self) -> int:
        """
        Returns distance measured by ultrasonic sensors in cm
        Error types:
        -1: Low signal and timeout reached
        -2: High signal and timeout reached
        -3: Negative distance
        -4: Error in time measurement

        Returns:
            int: distance measured by ultrasonic sensors in cm
        """
        time.sleep(self.SENSOR_SLEEP)
        try:
            self.__distance = self.__ultrasonic.distance()
        except:
            self.__distance = -2
        return self.__distance
    
    def collect_data(self) -> None:
        """
        Writes driving data to driving_dataframe
        """
        try:
            date_time = datetime.now()
            date_time_string = date_time.strftime("%Y-%d-%m %H:%M:%S")
            print()
            print(f"{date_time_string}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {self.distance}")
            self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction, self.distance]
        except:
            super().collect_data()

    def drive_mode_3(self, min_distance, angle:int=90, speed:int=30):
        """
        Fahrmodus 3 - Vorwärtsfahrt bis Hindernis:
        Fahren bis ein Hindernis im Weg ist und dann stoppen.
        """
        self.stop_requested = False
        if min_distance == None:
            min_distance=20
        print("-> drive_mode_3() called")

        seperator_needed = False

        try:
            while not self.should_stop():
                d = self.distance

                if  d > min_distance:
                    if seperator_needed:
                        sys.stdout.write(".")
                    sys.stdout.write(str(d))
                    sys.stdout.flush()
                    seperator_needed = True
                    self.drive(angle,speed)

                elif d <0:
                    # distance < 0 could mean an error or distance is to long to measure
                    # as we're not sure, we will just do nothing
                    # please note: vehicle will only start to move, if a valid distance is
                    # read at least once!
                    sys.stdout.write("-")
                    sys.stdout.flush()
                    seperator_needed = False
                    #self.drive(angle, speed) 

                else:
                    print()
                    print(f"*** STOP *** Abstand: {d}cm *** STOP ***")
                    print()
                    break

                time.sleep(0.05)

            self.stop(True)
            
        except KeyboardInterrupt:
            self.stop(True)


    def drive_mode_4(self, min_distance) -> None:
        """
        Fahrmodus 4 - Erkundungstour:
        Das Auto soll bei freier Fahrt die Fahrrichtung,'
        und optional auch die Geschwindigkeit, variieren. Im Falle eines Hindernisses soll
        das Auto die Fahrrichtung ändern und die Fahrt dann fortsetzen. Zur Änderung der
        Fahrrichtung ist dabei ein maximaler Lenkwinkel einzuschlagen und rückwärts zu
        fahren. Als Ergebnis soll das Auto den hindernsfreien Raum “erkunden”.
        """
        self.stop_requested = False
        angels_dict = super().angles_dict

        print("-> drive_mode_4() called")

        seperator_needed = False

        try:
            while not self.should_stop():
                angle_rand = random.randint(angels_dict["left"], angels_dict["right"])
                spd_rand = random.randint(10, 100)
                d = self.distance

                if  d > min_distance:
                    if seperator_needed:
                        sys.stdout.write(".")
                    sys.stdout.write(str(d))
                    sys.stdout.flush()
                    seperator_needed = True
                    self.drive(angle_rand,spd_rand)

                elif d <0:
                    # distance < 0 could mean an error or distance is to long to measure
                    # as we're not sure, we will just do nothing
                    # please note: vehicle will only start to move, if a valid distance is
                    # read at least once!
                    sys.stdout.write("-")
                    sys.stdout.flush()

                else:
                    print()
                    print(f"*** STOP *** Abstand: {d}cm *** STOP ***")
                    print()
                                 # Hindernis erkannt → Ausweichmanöver
                    print(f"\n*** Hindernis bei {d} cm → Ausweichen ***\n")

                    # Schritt 1: maximal nach links einlenken und rückwärts
                    self.drive(angels_dict["left"], -40)
                    self.safe_sleep(2)
                    if self.should_stop(): break

                    # Schritt 2: maximal nach rechts einlenken und vorwärts
                    self.drive(angels_dict["right"], 40)
                    self.safe_sleep(2)
                    if self.should_stop(): break
            time.sleep(0.05)       

        except KeyboardInterrupt:
            self.stop(True)
