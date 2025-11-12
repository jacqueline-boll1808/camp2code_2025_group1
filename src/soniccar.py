from datetime import datetime
import sys
import random
from src.basecar import *
from helpers.basisklassen import Ultrasonic

class SonicCar(BaseCar):
    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle)
        self.__ultrasonic = Ultrasonic()

    @property
    def distance(self):
        self.__distance = self.__ultrasonic.distance()
        return self.__distance

    def get_distance(self):
        return self.distance
    
    def drive(self, angle: int = None, speed: int = None):
        date_time = datetime.now().strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time}: drive({angle},{speed}) distance: {self.distance}")
        super().drive(angle, speed)

    def stop(self):
        """
        Sets the speed to 0. via backwheels.stop
        Sets steering_angle to 90
        """
        date_time = datetime.now().strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time}: angle: 90 speed: 0 direction: 0 distance: {self.distance}")
        super().stop()
    
    def drive_mode_3(self, min_distance, angle:int = 90, speed:int = 30):
        """
        Fahrmodus 3 - Vorwärtsfahrt bis Hindernis:
        Fahren bis ein Hindernis im Weg ist und dann stoppen.
        """
        print("-> drive_mode_3() called")

        seperator_needed = False

        while True:
            distance = self.distance
            if distance < 0:
                # distance < 0 could mean an error or distance is to long to measure
                # as we're not sure, we will just do nothing
                # please note: vehicle will only start to move, if a valid distance is
                # read at least once!
                sys.stdout.write("-")
                sys.stdout.flush()
                seperator_needed = False
            elif distance > min_distance:
                if seperator_needed:
                    sys.stdout.write(".")
                sys.stdout.write(str(distance))
                sys.stdout.flush()
                seperator_needed = True
                self.drive(angle,speed)
            else:
                print()
                print(f"*** STOP *** Abstand: {distance}cm *** STOP ***")
                print()
                break
        self.stop()

    def drive_mode_4(self, min_distance):
        """
        Fahrmodus 4 - Erkundungstour:
        Das Auto soll bei freier Fahrt die Fahrrichtung,'
        und optional auch die Geschwindigkeit, variieren. Im Falle eines Hindernisses soll
        das Auto die Fahrrichtung ändern und die Fahrt dann fortsetzen. Zur Änderung der
        Fahrrichtung ist dabei ein maximaler Lenkwinkel einzuschlagen und rückwärts zu
        fahren. Als Ergebnis soll das Auto den hindernsfreien Raum “erkunden”.
        """
        print("-> drive_mode_4() called")

        seperator_needed = False
        angels_dict = super().angles_dict
        try:
            while True:
                distance = self.distance
                
                angle_rand = random.randint(angels_dict["left"], angels_dict["right"])
                spd_rand = random.randint(10, 100)

                print(angle_rand)
                print(spd_rand)

                self.drive_mode_3(min_distance, angle_rand, spd_rand)

                # if distance < 0:
                #     # distance < 0 could mean an error or distance is to long to measure
                #     # as we're not sure, we will just do nothing
                #     # please note: vehicle will only start to move, if a valid distance is
                #     # read at least once!
                #     sys.stdout.write("-")
                #     sys.stdout.flush()
                #     seperator_needed = False
                # elif distance > min_distance:
                #     if seperator_needed:
                #         sys.stdout.write(" ")
                #     sys.stdout.write(str(distance))
                #     sys.stdout.flush()
                #     seperator_needed = True
                #     super().drive(90,30)

                print()
                print(f"*** RICHTUNGSÄNDERUNG ***")
                print()
                self.drive(angels_dict["left"],-30)
                time.sleep(3)
                self.drive(angels_dict["right"],30)
                time.sleep(3)
                self.drive(90,30)
        except KeyboardInterrupt: 
            self.stop()
        