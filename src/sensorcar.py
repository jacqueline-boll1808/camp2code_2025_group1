"""
SensorCar-Modul

Dieses Modul definiert die Klasse SensorCar, die von BaseCar erbt und
zusätzlich Ultraschall- und Infrarotsensoren integriert. Damit können
Abstände zu Hindernissen gemessen und Linien erkannt werden.

Fahrmodi:
    - Fahrmodus5: Linienverfolgung
"""

import time
from src.basecar import BaseCar
from src.helpers.basisklassen import Ultrasonic, Infrared


class SensorCar(BaseCar):
    """
    Fahrzeugklasse mit Sensorintegration.

    Erbt von BaseCar und erweitert die Funktionalität um:
        - Ultraschallsensor (Entfernungsmessung)
        - Infrarotsensor (Linienerkennung)

    Attribute:
        _ultrasonic (Ultrasonic): Objekt zur Abfrage des Ultraschallsensors.
        _infrared (Infrared): Objekt zur Abfrage des Infrarotsensors.
    """

    def __init__(self):
        """
        Initialisiert das SensorCar mit Ultraschall- und Infrarotsensoren.
        """
        super().__init__()
        self._ultrasonic = Ultrasonic()
        self._infrared = Infrared()

    def get_distance(self):
        """
        Führt eine Abfrage des Ultraschallsensors durch.

        Returns:
            float: Gemessene Entfernung in cm.
                   Bei Messfehler wird ein negativer Wert zurückgegeben.
        """
        dist = self._ultrasonic.distance()
        if dist < 0:
            print("Messfehler Ultraschall")
        else:
            print(f"Entfernung: {dist}cm")
        return dist

    def get_line_data(self):
        """
        Führt eine Abfrage des Infrarotsensors durch.

        Returns:
            list[int]: Digitale Sensordaten (z. B. 0/1 für Linienerkennung).
        """
        data = self._infrared.read_analog()
        print(f"Infrarot-Daten: {data}")
        return data

    def Fahrmodus5(self):
        """
        Fahrmodus 5: Linienverfolgung

        Ablauf:
            - 
        """
        data = self.get_line_data()
        Fahrmd_5_speed = 30
        self.drive(90, Fahrmd_5_speed)          # Geradeausfahrt mit Speed 30
        self.get_distance()                     # Ultraschallsensor-Abfrage
        self.get_line_data()                    # Infrarotsensor-Abfrage
        
        while True:
            data = self.get_line_data()
            if data[2] < data[0] and data[2] < data[1] and data[2] < data[3] and data[2] < data[4]:
                self.drive(90, Fahrmd_5_speed)
                print(f"Neue Daten: {data}")
                print(f"Korrekt. geradeaus")  
            elif data[1] < data[0] and data[1] < data[2] and data[1] < data[3] and data[1] < data[4]:
                self.drive(60, Fahrmd_5_speed)
                print(f"Neue Daten: {data}")
                print(f"Korrekt. leicht links")  
            elif data[0] < data[1] and data[0] < data[2] and data[0] < data[3] and data[0] < data[4]:
                self.drive(45, Fahrmd_5_speed)
                print(f"Neue Daten: {data}")
                print(f"Korrekt. stark links")  
            elif data[3] < data[0] and data[3] < data[1] and data[3] < data[2] and data[3] < data[4]:
                self.drive(120, Fahrmd_5_speed)
                print(f"Neue Daten: {data}")
                print(f"Korrekt. leicht rechts")  
            elif data[4] < data[0] and data[4] < data[1] and data[4] < data[2] and data[4] < data[3]:
                self.drive(135, Fahrmd_5_speed)
                print(f"Neue Daten: {data}")
                print(f"Korrekt. stark rechts")  
       
        time.sleep(10)                           # kurze Fahrt
        self.stop()                              # Fahrzeug stoppen
