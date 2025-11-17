import time

from .basecar import BaseCar
from .helpers.basisklassen import Ultrasonic

class SonicCar(BaseCar):
    def __init__(self):
        super().__init__()
        self._sensor = Ultrasonic()

    def get_distance(self):
        distance = self._sensor.distance()
        print(f"Entfernung: {distance}cm")
        return distance
    
    def Fahrmodus3(self):
        print("Test")
        self.drive(90, 30)

        while True:
            dist = self.get_distance()
            if dist < 20:
                print("Hindernis erkannt, Fahrzeug wird gestoppt.")
                self.stop()
                break
            time.sleep(0.1)

    def Fahrmodus4(self):
        self.drive(90, 30)

        while True:
            dist = self.get_distance()
            if dist < 20:
                print("Hindernis erkannt, Fahrzeug wird gewendet.")
                self.stop()
                time.sleep(0.1)
                self.drive(135, -30)
                time.sleep(3)
                self.stop()
                time.sleep(0.1)
                