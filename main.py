import json

from src.basecar import BaseCar
from src.helpers.basisklassen import *
from src.soniccar import SonicCar


def main():
    while True:
        print("\n~~~ Menü ~~~")
        print("1: Fahrmodus 1 starten")
        print("2: Fahrmodus 2 starten")
        print("3: Fahrmodus 3 starten")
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
        elif choice.lower() == "x":
            print("Programm beendet")
            break
        else:
            print("Ungültige Eingabe, bitte erneut versuchen.")

if __name__ == "__main__":
    main()