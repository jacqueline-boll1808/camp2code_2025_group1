"""
SonicCar-Modul

Dieses Modul definiert die Klasse SonicCar, die von BaseCar erbt und
einen Ultraschallsensor integriert. Damit können Hindernisse erkannt
und Ausweichmanöver durchgeführt werden.

Fahrmodi:
    - Fahrmodus3: Vorwärtsfahrt bis Hindernis
    - Fahrmodus4: Erkundungstour mit zufälligen Richtungsänderungen und Ausweichmanövern
"""

import time
import random
from src.logger import *
from .basecar import BaseCar
from .helpers.basisklassen import Ultrasonic


class SonicCar(BaseCar):
    """
    Fahrzeugklasse mit Ultraschallsensor.

    Erbt von BaseCar und erweitert die Funktionalität um:
        - Hinderniserkennung mittels Ultraschallsensor
        - Fahrmodi für Hindernisvermeidung und Erkundungstour

    Attribute:
        _sensor (Ultrasonic): Objekt zur Abfrage des Ultraschallsensors.
        running (bool): Steuerflag für Fahrmodus 4 (Erkundungstour).
    """

    def __init__(self):
        """
        Initialisiert das SonicCar mit Ultraschallsensor.
        """
        super().__init__()
        self._sensor = Ultrasonic()

    def get_distance(self):
        """
        Führt eine Abfrage des Ultraschallsensors durch.

        Returns:
            float: Gemessene Entfernung in cm.
                   Bei Messfehler wird ein negativer Wert zurückgegeben.
        """
        distance = self._sensor.distance()
        if distance < 0:
            print("Messfehler")
            return distance
        else:
            print(f"Entfernung: {distance}cm")
            return distance

    def Fahrmodus3(self):
        """
        Fahrmodus 3: Vorwärtsfahrt bis Hindernis.

        Ablauf:
            - Fahrzeug fährt geradeaus mit Geschwindigkeit 30.
            - Ultraschallsensor wird kontinuierlich abgefragt.
            - Sobald ein Hindernis < 20 cm erkannt wird, stoppt das Fahrzeug.
            - Fahrdaten werden gespeichert.
        """
        self.drive(90, 30)

        while True:
            dist = self.get_distance()
            if dist > 0 and dist < 20:
                print("Hindernis erkannt, Fahrzeug wird gestoppt.")
                self.stop()
                break
            time.sleep(0.1)

        self.logger.save_csv("fahrten.csv")

    def Fahrmodus4(self):
        """
        Fahrmodus 4: Erkundungstour mit Hindernisvermeidung.

        Ablauf:
            - Fahrzeug fährt geradeaus mit Geschwindigkeit 30.
            - Schleife über 30 Iterationen:
                - Ultraschallsensor wird abgefragt.
                - Bei Hindernis < 20 cm:
                    - Fahrzeug stoppt.
                    - Zufälliges Ausweichmanöver (Lenkwinkel 45° oder 135°).
                    - Rückwärtsfahrt für 2 Sekunden.
                    - Neue Vorwärtsfahrt mit zufälligem Lenkwinkel (60–120°).
                - Ohne Hindernis:
                    - Mit 5% Wahrscheinlichkeit wird die Richtung zufällig variiert.
                    - Fahrzeug fährt weiter geradeaus.
            - Nach Ende der Schleife stoppt das Fahrzeug.
            - Fahrdaten werden gespeichert.
        """
        self.running = True
        self.drive(90, 30)

        for i in range(30):
            dist = self.get_distance()
            print(i)

            if dist >= 0 and dist < 20:
                print("Hindernis erkannt --> Ausweichmanöver")
                self.stop()
                time.sleep(0.5)

                new_angle = random.choice([45, 135])
                self.steering_angle = new_angle
                self.drive(self.steering_angle, -30)  # Rückwärtsfahrt
                time.sleep(2)
                self.stop()
                self.drive(random.randint(60, 120), 30)  # Neue Vorwärtsfahrt

            else:
                if random.random() < 0.05:
                    new_angle = random.randint(60, 120)
                    print(f"Variiere Richtung: {new_angle}°")
                    self.steering_angle = new_angle
                self.drive(self.steering_angle, 30)

            time.sleep(1)

        self.stop()
        print("Fahrmodus 4 beendet")
        self.logger.save_csv("fahrten.csv")

    def stop_mode(self):
        """
        Stoppt Fahrmodus 4 (Erkundungstour).

        Setzt das Flag `running` auf False, sodass die Schleife beendet wird.
        """
        print("Stop-Befehl empfangen")
        self.running = False
