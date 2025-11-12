from src.basecar import *
from helpers.basisklassen import Ultrasonic

class SonicCar(BaseCar):
    MIN_DISTANCE = 80
    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle)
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
                # distance < 0 could mean an error or distance is to long to measure
                # as we're not sure, we will just do nothing
                # please note: vehicle will only start to move, if a valid distance is
                # read at least once!
                pass
            elif distance > self.MIN_DISTANCE:
                print(f"Abstand: {distance}cm")
                super().drive(90,30)
            else:
                print(f"Abstand: {distance}cm - STOP!")
                print()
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