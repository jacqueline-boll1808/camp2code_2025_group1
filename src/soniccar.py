import sys
import random
import time
from datetime import datetime
import pandas as pd
from src.basecar import BaseCar
from helpers.basisklassen import Ultrasonic
stop3 = False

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
            self.__distance = self.__ultrasonic.distance()
        except:
            self.__distance = -2
        return self.__distance
    
    def collect_data(self):
        date_time = datetime.now()
        date_time_string = date_time.strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time_string}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {self.distance}")
        self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction, self.distance]


    def drive_mode_3(self, min_distance, angle:int=90, speed:int=30):
        """
         Fahrmodus 3 - Vorwärtsfahrt bis Hindernis:
         Fahren bis ein Hindernis im Weg ist und dann stoppen.
        """
        self.stop_requested = False
        if min_distance == None:
            min_distance=20
        print("-> drive_mode_3() called")

        seperator_needed = False

        try:
            while not self.should_stop():
                d = self.distance

                if  d > min_distance:
                    if seperator_needed:
                        sys.stdout.write(".")
                    sys.stdout.write(str(d))
                    sys.stdout.flush()
                    seperator_needed = True
                    self.drive(angle,speed)

                elif d <0:
                    # distance < 0 could mean an error or distance is to long to measure
                    # as we're not sure, we will just do nothing
                    # please note: vehicle will only start to move, if a valid distance is
                    # read at least once!
                    sys.stdout.write("-")
                    sys.stdout.flush()
                    seperator_needed = False
                    #self.drive(angle, speed) 

                else:
                    print()
                    print(f"*** STOP *** Abstand: {d}cm *** STOP ***")
                    print()
                    break

                time.sleep(0.05)

            self.stop(True)
            
        except KeyboardInterrupt:
            stop3 = True
            self.stop(True)


    def drive_mode_4(self, min_distance):
        """
        Fahrmodus 4 - Erkundungstour:
        Das Auto soll bei freier Fahrt die Fahrrichtung,'
        und optional auch die Geschwindigkeit, variieren. Im Falle eines Hindernisses soll
        das Auto die Fahrrichtung ändern und die Fahrt dann fortsetzen. Zur Änderung der
        Fahrrichtung ist dabei ein maximaler Lenkwinkel einzuschlagen und rückwärts zu
        fahren. Als Ergebnis soll das Auto den hindernsfreien Raum “erkunden”.
        """
        self.stop_requested = False
        angels_dict = super().angles_dict

        print("-> drive_mode_4() called")

        seperator_needed = False

        try:
            while not self.should_stop():
                angle_rand = random.randint(angels_dict["left"], angels_dict["right"])
                spd_rand = random.randint(10, 100)
                d = self.distance

                if  d > min_distance:
                    if seperator_needed:
                        sys.stdout.write(".")
                    sys.stdout.write(str(d))
                    sys.stdout.flush()
                    seperator_needed = True
                    self.drive(angle_rand,spd_rand)

                elif d <0:
                    # distance < 0 could mean an error or distance is to long to measure
                    # as we're not sure, we will just do nothing
                    # please note: vehicle will only start to move, if a valid distance is
                    # read at least once!
                    sys.stdout.write("-")
                    sys.stdout.flush()

                else:
                    print()
                    print(f"*** STOP *** Abstand: {d}cm *** STOP ***")
                    print()
                                 # Hindernis erkannt → Ausweichmanöver
                    print(f"\n*** Hindernis bei {d} cm → Ausweichen ***\n")

                    # Schritt 1: maximal nach links einlenken und rückwärts
                    self.drive(angels_dict["left"], -40)
                    self.safe_sleep(2)
                    if self.should_stop(): break

                    # Schritt 2: maximal nach rechts einlenken und vorwärts
                    self.drive(angels_dict["right"], 40)
                    self.safe_sleep(2)
                    if self.should_stop(): break
            time.sleep(0.05)       

        except KeyboardInterrupt:
            self.stop(True)
