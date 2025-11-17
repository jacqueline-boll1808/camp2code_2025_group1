import time
import random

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
        self.running = True
        self.drive(90,30)

        while self.running:
            dist = self.get_distance()
        
            if dist < 20:
                print("Hindernis erkannt --> Ausweichmanöver")
                self.stop()
                time.sleep(0.5)

                new_angle = random.choice([45, 135])
                self.steering_angle = new_angle
                self.drive(self.steering_angle, -30)
                time.sleep(2)
                self.stop()
                self.drive(random.randint(60, 120), 30)

            else:
                if random.random() < 0.05:
                    new_angle = random.randint(60, 120)
                    print(f"Variiere Richtung: {new_angle}°")
                    self.steering_angle = new_angle
            time.sleep(0.2)
        
        self.stop()
        print("Fahrmodus 4 beendet")
    
    def stop_mode(self):
        print("Stop-Befehl empfangen")
        self.running = False
