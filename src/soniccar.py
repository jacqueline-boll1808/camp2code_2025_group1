from src.basecar import *
from helpers.basisklassen import Ultrasonic

class SonicCar(BaseCar):
    MIN_DISTANCE = 80
    def __init__(self) -> None:
        super().__init__(self)
        self.__ultrasonic = Ultrasonic()

    def get_distance(self):
        return self.__ultrasonic.distance()
    
    def drive_mode_3(self):
        """
        Fahrmodus 3 - Vorwärtsfahrt bis Hindernis:
        Fahren bis ein Hindernis im Weg ist und dann stoppen.
        """
        print("-> drive_mode_3() called")

        while True:
            distance = self.get_distance()
            
            if distance < 0:
                #ignore distances < 0
                pass
            elif distance > self.MIN_DISTANCE:
                print(f"Abstand: {distance}cm")
                super().drive(90,30)
            else:
                print(f"Abstand: {distance}cm - STOP!")
                break
        super().stop()

    def drive_mode_4(self):
        """
        Fahrmodus 4 ‑ Erkundungstour:
        Das Auto soll bei freier Fahrt die Fahrrichtung,'
        und optional auch die Geschwindigkeit, variieren. Im Falle eines Hindernisses soll
        das Auto die Fahrrichtung ändern und die Fahrt dann fortsetzen. Zur Änderung der
        Fahrrichtung ist dabei ein maximaler Lenkwinkel einzuschlagen und rückwärts zu
        fahren. Als Ergebnis soll das Auto den hindernsfreien Raum “erkunden”.
        """
        print("-> drive_mode_3() called")