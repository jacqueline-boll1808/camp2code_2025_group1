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
from src.soniccar import SonicCar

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
        self._stop_requested = False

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
        Fahrmodus 5: Linienverfolgung mit Stop am Ende der Linie.

        Ablauf:
            - Fahrzeug fährt mit konstanter Geschwindigkeit.
            - Kleinster IR-Wert bestimmt die Position der Linie.
            - Je nach Sensorindex wird der Lenkwinkel angepasst.
            - Stoppt automatisch, wenn kein Sensor mehr die Linie erkennt.
        """
        #Fahrmd_5_speed = 30                #LÖSCHEN?
        #self.drive(90, Fahrmd_5_speed)     #LÖSCHEN?

        # Mapping: Sensorindex -> Lenkwinkel + Text
        steering_map = {
            0: (45, "stark links"),
            1: (70, "leicht links"),
            2: (90, "geradeaus"),
            3: (110, "leicht rechts"),
            4: (135, "stark rechts"),
        }

        while True:
            data = self.get_line_data()
            print(f"Neue Daten: {data}")


            Fahrmd_5_speed = self.config.get("line_follow_speed", 30)
            stop_threshold = self.config.get("line_follow_stop_threshold", 70)
        

            # Stop-Bedingung: alle Sensoren sehen nur Boden (hohe Werte)
            # Hier Beispiel: wenn alle Werte > stop_threshold -> Linie zu Ende
            if all(v > stop_threshold for v in data):
                print("Linie zu Ende -> Stop")
                self.stop()
                break

            # Kleinster Wert bestimmt die Richtung
            min_index = data.index(min(data))
            angle, text = steering_map[min_index]

            # Abbruch durch Benutzer
            if self._stop_requested:
                print("Abbruch durch Benutzer")
                self.stop()
                break

            self.drive(angle, Fahrmd_5_speed)
            print(f"Korrektur: {text}")
            time.sleep(0.1)

        print("Fahrmodus 5 beendet")
        self.logger.save_csv("fahrten.csv")


    def Fahrmodus6(self):
        """
        Fahrmodus 6: Linienverfolgung mit korrektur bei unterschreiten des Lenkwinkels.

        Ablauf:
            -Fahrzeug folgt der Linie wie in Fahrmodus 5
            -Bei Verlassen (alle Sensorwerte groeßer stop_threshold) der Linie setzt das Fzg.
                zurück und fährt mit entgegengesetztem Lenkwinkel, fährt vorwärts mit zuletzt bekannten 
                vorwärts Lenkwinkel
            Ziel: Rückwärtsmanöver um Linie wiederzufinden 
        """
        # Mapping: Sensorindex -> Lenkwinkel + Text
        steering_map = {
            0: (45, "stark links"),
            1: (70, "leicht links"),
            2: (90, "geradeaus"),
            3: (110, "leicht rechts"),
            4: (135, "stark rechts"),
        }

        while True:
            data = self.get_line_data()
            print(f"Neue Daten: {data}")


            Fahrmd_5_speed = self.config.get("line_follow_speed", 30)
            stop_threshold = self.config.get("line_follow_stop_threshold", 70)
            
          

            # Stop-Bedingung: alle Sensoren sehen nur Boden (hohe Werte), 
            # Gegenwinkel wird für rückwärts Fahren gewählt, 0,5 Sekunden RW.
            # Vorwärts mit (rmeinder_angle), gemerktem Winkel aus letzter Vorwärtsfahrt
            if all(v > stop_threshold for v in data):
                print("Linie zu Ende -> Stop")
                self.stop()
                self.drive(backward_angle, -30)
                time.sleep(0.5)
                self.drive(reminder_angle, 30)

            if self._stop_requested:
                print("Abbruch durch Benutzer")
                self.stop()
                break

            # Kleinster Wert bestimmt die Richtung
            min_index = data.index(min(data))
            angle, text = steering_map[min_index]
            reminder_angle = angle 
            self.drive(angle, Fahrmd_5_speed)
            print(f"Korrektur: {text}")
            time.sleep(0.1)

            #Rückwärtswinkel definieren als Gegenwinkel zu angle = reminder_winkel
            if reminder_angle == 45:
                backward_angle = 135
            elif reminder_angle == 135:
                backward_angle = 45

        print("Fahrmodus 6 beendet")
        self.logger.save_csv("fahrten.csv")



    def Fahrmodus7(self):
        """
        Fahrmodus 7: Linienverfolgung mit korrektur bei unterschreiten des Lenkwinkels und HINDERNISSERKENNUNG.

        Ablauf:
            -Fahrzeug folgt der Linie wie in Fahrmodus 5 und 6
            -Bei Verlassen (alle Sensorwerte groeßer stop_threshold) der Linie setzt das Fzg.
                zurück und fährt mit entgegengesetztem Lenkwinkel, fährt vorwärts mit zuletzt bekannten 
                vorwärts Lenkwinkel
            -Abfrage des Ultraschallsensor zum sofortigen Beenden der Fahrt, wenn Hinderniss kleiner 20cm
            Ziel: Rückwärtsmanöver um Linie wiederzufinden und/oder Stop durch unterschreiten 
            des Abstands des Ultraschassensors
        """
    	# Mapping: Sensorindex -> Lenkwinkel + Text
        steering_map = {
            0: (45, "stark links"),
            1: (70, "leicht links"),
            2: (90, "geradeaus"),
            3: (110, "leicht rechts"),
            4: (135, "stark rechts"),
        }

        while True:
            data = self.get_line_data()
            print(f"Neue Daten: {data}")


            Fahrmd_5_speed = self.config.get("line_follow_speed", 30)
            stop_threshold = self.config.get("line_follow_stop_threshold", 70)
            dist = self.get_distance()
            
            #Untraschallsensor Wert Unterschreitung stoppt Schleifenablauf bei kleiner 20cm
            if dist > 0 and dist < 20:
                print("Hindernis erkannt, Fahrzeug wird gestoppt.")
                self.stop()
                break
            time.sleep(0.1)
          

            # Stop-Bedingung: alle Sensoren sehen nur Boden (hohe Werte)
            # Hier Beispiel: wenn alle Werte > stop_threshold -> Linie zu Ende
            if all(v > stop_threshold for v in data):
                print("Linie zu Ende -> Stop")
                self.stop()
                self.drive(backward_angle, -30)
                time.sleep(1)
                self.drive(reminder_angle, 30)

            if self._stop_requested:
                print("Abbruch durch Benutzer")
                self.stop()
                break


            # Kleinster Wert bestimmt die Richtung
            min_index = data.index(min(data))
            angle, text = steering_map[min_index]
            reminder_angle = angle 
            self.drive(angle, Fahrmd_5_speed)
            print(f"Korrektur: {text}")
            time.sleep(0.1)

            #Rückwärtswinkel definieren als Gegenwinkel zu angle = reminder_winkel
            if reminder_angle == 45:
                backward_angle = 135
            elif reminder_angle == 135:
                backward_angle = 45

        print("Fahrmodus 7 beendet")
        self.logger.save_csv("fahrten.csv")  