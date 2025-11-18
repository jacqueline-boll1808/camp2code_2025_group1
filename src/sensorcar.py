import time
from src.basecar import BaseCar
from src.helpers.basisklassen import Ultrasonic, Infrared

class SensorCar(BaseCar):
    def __init__(self):
        super().__init__()
        self._ultrasonic = Ultrasonic()
        self._infrared = Infrared()

    def get_distance(self):
        """Ultraschallsensor-Abfrage"""
        dist = self._ultrasonic.distance()
        if dist < 0:
            print("Messfehler Ultraschall")
        else:
            print(f"Entfernung: {dist}cm")
        return dist
    
    def get_line_data(self):
        """Infrarotsensor-Abfrage"""
        data = self._infrared.read_digital()
        print(f"Infrarot-Daten: {data}")
        return data
    
    def Fahrmodus5(self):
        self.drive(90, 30)
        self.get_distance()
        self.get_line_data()
        time.sleep(3)
        self.stop()
