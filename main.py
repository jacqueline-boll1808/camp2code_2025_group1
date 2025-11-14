import json

from src.basecar import BaseCar
from src.helpers.basisklassen import *


def main():
    car = BaseCar()

    while True:
        print("\n~~~ Menü ~~~")1
        print("1: Fahrmodus 1 starten")
        print("2: Fahrmodus 2 starten")
        print("3: Stop")
        print("x: Beenden")

        choice = input("Bitte wählen:")

        if choice == "1":
            print("Starte Fahrmodus 1...")
            car.Fahrmodus1()
        elif choice == "2":
            print("Starte Fahrmodus 2...")
            car.Fahrmodus2()
        elif choice == "3":
            print("Stoppe Fahrzeug...")
            car.stop()
        elif choice.lower() == "x":
            print("Programm beendet")
            break
        else:
            print("Ungültige Eingabe, bitte erneut versuchen.")

if __name__ == "__main__":
    main()