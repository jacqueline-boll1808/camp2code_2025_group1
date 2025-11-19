"""
BaseCar-Modul

Dieses Modul definiert die Klasse BaseCar, die grundlegende Fahrfunktionen
für ein Fahrzeug bereitstellt. Sie steuert Vorder- und Hinterräder, verwaltet
Geschwindigkeit und Lenkwinkel und bietet vordefinierte Fahrmodi.

Fahrmodi:
    - Fahrmodus1: Vorwärts- und Rückwärtsfahrt
    - Fahrmodus2: Kreisfahrt (rechts/links)
"""

from .helpers.basisklassen import *
from src.logger import *
import time
import json


class BaseCar:
    """
    Klasse für ein Basisfahrzeug mit grundlegenden Fahrfunktionen.

    Attribute:
        turning_offset (int): Korrekturwert für den Lenkwinkel.
        forward_A (int): Konfigurationswert für Vorwärtsfahrt (Motor A).
        forward_B (int): Konfigurationswert für Vorwärtsfahrt (Motor B).
        _steering_angle (int): Aktueller Lenkwinkel.
        _speed (int): Aktuelle Geschwindigkeit (-100 bis 100).
        _direction (int): Fahrtrichtung (1 = vorwärts, -1 = rückwärts, 0 = stillstand).
        _frontwheels (FrontWheels): Objekt zur Steuerung der Vorderräder.
        _backwheels (BackWheels): Objekt zur Steuerung der Hinterräder.
        logger (CarLogger): Logger zur Aufzeichnung von Fahrdaten.
    """

    def __init__(self, config="src/helpers/config.json"):
        """
        Initialisiert das Fahrzeug mit Konfigurationswerten aus einer JSON-Datei.

        Args:
            config (str): Pfad zur Konfigurationsdatei.
        """
        with open(config, "r") as f:
            self.config = json.load(f)

        self.turning_offset = self.config.get("turning_offset", 0)
        self.forward_A = self.config.get("forward_A", 0)
        self.forward_B = self.config.get("forward_B", 0)

        self._steering_angle = None     # Standard: geradeaus
        self._speed = None              # Standard: stillstand
        self._direction = None          # Standard: vorwärts
        self._frontwheels = FrontWheels()
        self._backwheels = BackWheels()
        self.logger = CarLogger()

    @property
    def steering_angle(self):
        """Aktueller Lenkwinkel des Fahrzeugs (int)."""
        return self._steering_angle

    @steering_angle.setter
    def steering_angle(self, value: int):
        """
        Setzt den Lenkwinkel des Fahrzeugs.

        Args:
            value (int): Gewünschter Lenkwinkel (wird durch turning_offset korrigiert).
        """
        value += self.turning_offset

        # Begrenzung des Lenkwinkels
        if value > 135:
            value = 135
        elif value < 45:
            value = 45

        self._steering_angle = value
        self._frontwheels.turn(self._steering_angle)

    @property
    def speed(self):
        """Aktuelle Geschwindigkeit des Fahrzeugs (-100 bis 100)."""
        return self._speed

    @speed.setter
    def speed(self, value: int):
        """
        Setzt die Geschwindigkeit des Fahrzeugs.

        Args:
            value (int): Geschwindigkeit (-100 bis 100).
                         Positive Werte = vorwärts, negative Werte = rückwärts.
        """
        # Begrenzung der Geschwindigkeit
        if value > 100:
            value = 100
        elif value < -100:
            value = -100
        self._speed = value

        # Richtung steuern
        if value > 0:
            self._backwheels.forward()
        elif value < 0:
            self._backwheels.backward()
        else:
            self._backwheels.stop()

        # Hardware ansteuern (Vorzeichen wird entfernt)
        self._backwheels.speed = abs(value)

    @property
    def direction(self):
        """
        Gibt die Fahrtrichtung zurück.

        Returns:
            int: 1 = vorwärts, -1 = rückwärts, 0 = stillstand.
        """
        if self.speed > 0:
            return 1
        elif self.speed < 0:
            return -1
        else:
            return 0

    def drive(self, steering_angle: int = None, speed: int = None):
        """
        Steuert das Fahrzeug mit gegebenem Lenkwinkel und Geschwindigkeit.

        Args:
            steering_angle (int, optional): Lenkwinkel.
            speed (int, optional): Geschwindigkeit.
        """
        if steering_angle is not None:
            self.steering_angle = steering_angle
        if speed is not None:
            self.speed = speed

        print(f"steering_angle: {self.steering_angle}, speed: {self.speed}, direction: {self.direction}")
        self.logger.log(speed=self.speed, angle=self.steering_angle, direction=self.direction)

    def stop(self):
        """
        Stoppt das Fahrzeug und setzt den Lenkwinkel auf geradeaus (90°).
        """
        self._backwheels.stop()
        self.steering_angle = 90
        print(f"steering_angle: {self.steering_angle}, speed: {self.speed}, direction: {self.direction} --> STOP <--")
        self.logger.log(speed=self.speed, angle=self.steering_angle, direction=self.direction)

    def Fahrmodus1(self):
        """
        Fahrmodus 1: Vorwärts- und Rückwärtsfahrt.
        - Vorwärts für 3 Sekunden
        - Stop für 1 Sekunde
        - Rückwärts für 3 Sekunden
        - Stop
        """
        self.drive(90, 30)
        time.sleep(3)
        self.stop()
        time.sleep(1)
        self.drive(90, -30)
        time.sleep(3)
        self.stop()
        self.logger.save_csv("fahrten.csv")

    def Fahrmodus2(self):
        """
        Fahrmodus 2: Kreisfahrt.
        - Kombination aus Vorwärts- und Rückwärtsfahrten mit Lenkwinkeln 135° (rechts) und 45° (links).
        - Mehrere Sequenzen mit Stopps dazwischen.
        """
        self.drive(90, 30)
        time.sleep(1)
        self.drive(135, 30)
        time.sleep(8)
        self.stop()
        time.sleep(1)
        self.drive(135, -30)
        time.sleep(8)
        self.stop()
        time.sleep(1)
        self.drive(90, -30)
        time.sleep(1)
        self.stop()
        time.sleep(1)
        self.drive(90, 30)
        time.sleep(1)
        self.drive(45, 30)
        time.sleep(8)
        self.stop()
        time.sleep(1)
        self.drive(45, -30)
        time.sleep(8)
        self.stop()
        time.sleep(1)
        self.drive(90, -30)
        time.sleep(1)
        self.stop()
        time.sleep(1)
        self.logger.save_csv("fahrten.csv")
