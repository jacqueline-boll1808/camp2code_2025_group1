import sys
import random
import time
from datetime import datetime
import pandas as pd
from src.basecar import BaseCar
from helpers.basisklassen import Ultrasonic

stop_mode3 = False

class SonicCar(BaseCar):
    SENSOR_SLEEP = 0.06

    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle)
        self._SonicCar__ultrasonic = Ultrasonic()
        self.driving_dataframe = pd.DataFrame(columns=["timestamp","speed","steering_angle","direction","distance"])

    @property
    def distance(self):
        time.sleep(self.SENSOR_SLEEP)
        try:
            return self._SonicCar__ultrasonic.distance()
        except:
            return None


    def drive_mode_3(self, min_distance, angle:int=90, speed:int=30, stop = True):
        self.stop_requested = False
        print("-> drive_mode_3() called")
        while not self.should_stop():
            d = self.distance
            if d is None or d > min_distance:
                if self.should_stop(): 
                    stop_mode3 = True
                    break
                self.drive(angle, speed)
                print(d)
            elif d <0:
                if self.should_stop(): 
                    stop_mode3 = True
                    break
                self.drive(angle, speed)
                print('-')
            else:
                if self.should_stop(): 
                    stop_mode3 = True
                    break
                print(f"*** Hindernis erkannt: {d}cm *** STOP ***")
                break
            time.sleep(0.05)
        self.stop(stop)

    def drive_mode_4(self, min_distance):
        self.stop_requested = False
        print("-> drive_mode_4() called")
        angels_dict = super().angles_dict
        stop_mod3 = False
        while not self.should_stop() or not stop_mod3:
            angle_rand = random.randint(angels_dict["left"], angels_dict["right"])
            spd_rand = random.randint(10, 100)
            self.drive_mode_3(min_distance, angle_rand, spd_rand, False)
            if self.should_stop() or not stop_mod3: break
            # Richtungsänderung
            self.drive(angels_dict["left"], -30)
            for _ in range(int(3*20)):
                if self.should_stop() or not stop_mod3: break
                time.sleep(0.05)
            self.drive(angels_dict["right"], 30)
            for _ in range(int(3*20)):
                if self.should_stop() or not stop_mod3: break
                time.sleep(0.05)
            self.drive(90, 30)
        self.stop(True)
