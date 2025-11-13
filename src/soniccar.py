import sys
import random
from src.basecar import *
from helpers.basisklassen import Ultrasonic

class SonicCar(BaseCar):
    def __init__(self, turning_offset:int = 0, forward_A:int = 0, forward_B:int = 0, steering_angle:int = 90) -> None:
        super().__init__(turning_offset, forward_A, forward_B, steering_angle)
        self.driving_dataframe = pd.DataFrame(columns=["timestamp", "speed", "steering_angle", "direction", "distance"])
        self.__ultrasonic = Ultrasonic()

    @property
    def distance(self) -> int:
        """returns distance measured by ultrasonic sensors
        Error types:
            -1: Low signal and timeout reached
            -2: High signal and timeout reached
            -3: Negative distance
            -4: Error in time measurement

        Returns:
            int: distance as returned by Ultrasonic.distance(): Distance in cm for a single measurement. Negative values for errors.
        """
        time.sleep(0.06)
        self.__distance = self.__ultrasonic.distance()
        return self.__distance


    def collect_data(self):
        date_time = datetime.now().strftime("%Y-%d-%m %H:%M:%S")
        print()
        print(f"{date_time}: angle: {self.steering_angle}° speed: {self.speed} direction: {self.direction} distance: {self.distance}")
        self.driving_dataframe.loc[len(self.driving_dataframe)] = [date_time, self.speed, self.steering_angle, self.direction, self.distance]

    def drive_mode_3(self, min_distance, angle:int = 90, speed:int = 30) -> None:
        """
        Fahrmodus 3 - Vorwärtsfahrt bis Hindernis:
        Fahren bis ein Hindernis im Weg ist und dann stoppen.
        """
        print("-> drive_mode_3() called")

        seperator_needed = False
        try:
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
        except KeyboardInterrupt:
            self.stop()

    def drive_mode_4(self, min_distance) -> None:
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
        