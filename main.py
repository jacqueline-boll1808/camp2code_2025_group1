"""
Hauptmenü-Skript für die Fahrzeugsteuerung.

Dieses Modul stellt ein Konsolenmenü bereit, über das verschiedene Fahrmodi
gestartet werden können. Es dient als Einstiegspunkt für die Projektarbeit
und ruft die entsprechenden Klassenmethoden der Fahrzeugtypen auf.

Fahrmodi:
    1: Vorwärts/Rückwärts (BaseCar)
    2: Kreisfahrt (BaseCar)
    3: Vorwärts bis Hindernis (SonicCar)
    4: Erkundungstour (SonicCar, mit Untermenü)
    5: Linienverfolgung (SensorCar)
    x: Programm beenden
"""

from src.basecar import BaseCar
from src.helpers.basisklassen import *  # Hilfsklassen (Details siehe Modul)
from src.soniccar import SonicCar
from src.sensorcar import SensorCar


def main():
    """
    Hauptfunktion des Programms.

    Stellt ein Endlos-Menü bereit, über das der Benutzer verschiedene
    Fahrmodi auswählen kann. Je nach Auswahl wird ein Fahrzeugobjekt
    instanziiert und der entsprechende Fahrmodus gestartet.

    Ablauf:
        - Menüausgabe in der Konsole
        - Benutzereingabe (input)
        - Start des gewählten Fahrmodus
        - Fehlerbehandlung bei ungültiger Eingabe
    """
    while True:
        print("\n~~~ Menü ~~~")
        print("1: Fahrmodus 1 starten", "Vorwärts/Rückwärts")
        print("2: Fahrmodus 2 starten", "Kreisfahrt")
        print("3: Fahrmodus 3 starten", "Vorwärts bis Hindernis")
        print("4: Fahrmodus 4 starten", "Erkundungstour")
        print("5: Fahrmodus 5 starten", "Linienverfolgung bis STOP")
        print("6: Fahrmodus 6 starten", "erweiterte Linieverfolgung")
        print("7: Fahrmodus 7 starten", "erweiterte Linieverfolgung mit Hindernisserkennung")
        print("x: Beenden")

        choice = input("Bitte wählen:")

        if choice == "1":
            car = BaseCar()
            print("Starte Fahrmodus 1...")
            car.Fahrmodus1()

        elif choice == "2":
            car = BaseCar()
            print("Starte Fahrmodus 2...")
            car.Fahrmodus2()

        elif choice == "3":
            car = SonicCar()
            print("Starte Fahrmodus 3...")
            car.Fahrmodus3()

        elif choice == "4":
            car = SonicCar()
            print("Starte Fahrmodus 4")
            car.Fahrmodus4()

            # Untermenü für Fahrmodus 4
            while car.running:
                print("\n--- Fahrmodus 4 Menü ---")
                print("s: Fahrzeug stoppen")
                print("b: Zurück zum Hauptmenü")
                sub_choice = input("Bitte wählen:")
                if sub_choice.lower() == "s":
                    car.stop_mode()
                elif sub_choice.lower() == "b":
                    car.stop_mode()
                    break

        elif choice == "5":
            car = SensorCar()
            print("Starte Fahrmodus 5")
            car.Fahrmodus5()

        elif choice == "6":
            car = SensorCar()
            print("Starte Fahrmodus 6")
            car.Fahrmodus6()

        elif choice == "7":
            car = SensorCar()
            print("Starte Fahrmodus 7")
            car.Fahrmodus7()

        elif choice.lower() == "x":
            car = BaseCar()
            print("Programm beendet")
            car.stop()
            break

        else:
            print("Ungültige Eingabe, bitte erneut versuchen.")


if __name__ == "__main__":
    main()
