from datetime import datetime
import sys
from src.basecar import *
from src.sensorcar import *
from src.soniccar import SonicCar

class CarDataCollector():
    def __init__(self) -> None:
        pass

    def collect(self, car: BaseCar):
        date_time = datetime.now().strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time}: angle: {car.steering_angle}° speed: {car.speed} direction: {car.direction} distance: n.a.")

    def collect(self, car: SensorCar):
        date_time = datetime.now().strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time}: angle: {car.steering_angle}° speed: {car.speed} direction: {car.direction} distance: n.a.")

    def collect(self, car: SonicCar):
        date_time = datetime.now().strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time}: angle: {car.steering_angle}° speed: {car.speed} direction: {car.direction} distance: {car.distance}")