import time
from datetime import datetime
import pandas as pd
import logging
import os
from helpers.basisklassen import FrontWheels, BackWheels

class BaseCar():
    MAX_SPEED = 100
    MIN_SPEED = -100

    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90, speed: int = 0) -> None:
        self.__front_wheels = FrontWheels(turning_offset)
        self.__back_wheels = BackWheels(forward_A=forward_A, forward_B=forward_B)
        self.steering_angle = steering_angle
        self.__angles_dict = self.__front_wheels.get_angles()
        self.__speed = speed
        self.driving_dataframe = pd.DataFrame(columns=["timestamp","speed","steering_angle","direction","distance"])
        self.stop_requested = False
        self.__ultrasonic = None  # wird in SonicCar gesetzt

    @property
    def steering_angle(self) -> int:
        return self.__steering_angle

    @steering_angle.setter
    def steering_angle(self, angle: int) -> None:
        self.__steering_angle = angle
        self.__front_wheels.turn(angle)

    @property
    def speed(self) -> int:
        return self.__speed
    
    @speed.setter
    def speed(self, speed:int) -> None:
        if speed > BaseCar.MAX_SPEED:
            self.__speed = BaseCar.MAX_SPEED
        elif speed < BaseCar.MIN_SPEED:
            self.__speed = BaseCar.MIN_SPEED
        else:
            self.__speed = speed

        if self.__speed > 0:
            self.__back_wheels.forward()
        elif self.__speed < 0:
            self.__back_wheels.backward()
        else:
            self.__back_wheels.stop()
        self.__back_wheels.speed = abs(self.__speed)

    @property
    def direction(self) -> int:
        if self.speed > 0: return 1
        elif self.speed < 0: return -1
        return 0

    @property
    def angles_dict(self) -> dict:
        return self.__angles_dict

    def drive(self, angle: int = None, speed: int = None) -> None:
        if angle is not None and self.steering_angle != angle:
            self.steering_angle = angle
        if speed is not None and self.speed != speed:
            self.speed = speed
        self.collect_data()
        
    def should_stop(self):
        return self.stop_requested

    def safe_sleep(self, duration):
        for _ in range(int(duration * 20)):
            if self.should_stop():
                break
            time.sleep(0.05)
    
    def stop(self, end: bool) -> None:
        if not end:
            # echter Benutzer-Stop
            self.stop_requested = True
        else:
            # automatisches Ende eines Fahrmodus blockiert keinen Neustart
            self.stop_requested = False

        self.__back_wheels.stop()
        self.steering_angle = 90
        self.collect_data()
    
    def collect_data(self):
        date_time = datetime.now()
        distance = None
        if hasattr(self, "_SonicCar__ultrasonic"):
            try:
                distance = self._SonicCar__ultrasonic.distance()
            except:
                distance = None
        self.driving_dataframe.loc[len(self.driving_dataframe)] = [
            date_time, self.speed, self.steering_angle, self.direction, distance
        ]
        print(f"{date_time}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {distance}")

    # Mode 1
    def drive_mode_1(self) -> None:
        self.stop_requested = False
        self.drive(self.angles_dict["straight"], 30)
        self.safe_sleep(3)
        if self.should_stop(): return
        self.stop(False)
        self.safe_sleep(1)
        if self.should_stop(): return
        self.drive(self.angles_dict["straight"], -30)
        self.safe_sleep(3)
        if self.should_stop(): return
        self.stop(True)

    # Mode 2
    def drive_mode_2(self) -> None:
        self.stop_requested = False
        # Rechtskreise
        self.drive(self.angles_dict["straight"], 30)
        self.safe_sleep(1)
        if self.should_stop(): return
        self.drive(self.angles_dict["right"], 30)
        self.safe_sleep(8)
        if self.should_stop(): return
        self.stop(False)
        self.safe_sleep(1)
        if self.should_stop(): return
        self.drive(self.angles_dict["right"], -30)
        self.safe_sleep(8)
        if self.should_stop(): return
        self.drive(self.angles_dict["straight"], -30)
        self.safe_sleep(1)
        if self.should_stop(): return
        self.stop(False)
        self.safe_sleep(1)
        # Linkskreise
        self.drive(self.angles_dict["straight"], 30)
        self.safe_sleep(1)
        if self.should_stop(): return
        self.drive(self.angles_dict["left"], 30)
        self.safe_sleep(8)
        if self.should_stop(): return
        self.stop(False)
        self.safe_sleep(1)
        if self.should_stop(): return
        self.drive(self.angles_dict["left"], -30)
        self.safe_sleep(8)
        if self.should_stop(): return
        self.drive(self.angles_dict["straight"], -30)
        self.safe_sleep(1)
        if self.should_stop(): return
        self.stop(True)

    def export_log(self, output_path):
        logging.info("\n" + self.driving_dataframe.to_string(index=False))
        self.driving_dataframe.to_csv(output_path, mode='a', na_rep='0', index=False, header=not os.path.exists(output_path))
