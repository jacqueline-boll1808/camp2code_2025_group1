from src.soniccar import *
from helpers.basisklassen import Infrared
import pandas as pd
class SensorCar(SonicCar):
    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90, references: list = [300, 300, 300, 300, 300]) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle)
        self.driving_dataframe = pd.DataFrame(columns=["timestamp", "speed", "steering_angle", "direction", "distance", "references"])
        self.__infrared = Infrared()
        self.__infrared.cali_references()

    @property
    def analog_data(self) -> list:
        return self.__infrared.read_analog()

    def collect_data(self) ->None:
        date_time = datetime.now()
        date_time_string = date_time.strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time_string}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {self.distance}")
        self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction, self.distance, self.analog_data]

    def drive_mode_5(self) ->None:
        pass

    def drive_mode_6(self) -> None:
        pass

    def drive_mode_7(self) -> None:
        pass
