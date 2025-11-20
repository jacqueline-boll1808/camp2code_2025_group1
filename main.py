'''
    Information: main programm for project phase 1, week 1
    File name: main.py
    Author: Stephan Augustyniak, Christian Bauer, Jacqueline Boll, Tobias Brandenburg, Michael Dornseifer
    Date created: 2025-11-11
    Date last modified: 2025-11-11
    Python Version: 3.7
    Usage: call python3 main.py
'''
import click
import time
import numpy as np
import math
import json
import threading

from src.basecar import *
from src.soniccar import *
from src.sensorcar import *
from helpers.dash_data_collector import DataCollector


dash_app_started = False
collector = None

# Logger einrichten
logging.basicConfig(
    filename="drive_recorder.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


def setup_data_collector(car_instance) -> None:
    global collector, dash_app_started

    
    if collector is None:
        collector = DataCollector(car=car_instance, interval=0.5, max_points=100)
    else:
        collector.car = car_instance  # Fahrzeug aktualisieren


    #collector = DataCollector(car_instance, interval=0.5)
    # Daten-Thread starten
    collector_thread = threading.Thread(target=collector.run, daemon=True)
    collector_thread.start()
    time.sleep(1)

    # Dash-App nur einmal starten
    if not dash_app_started:
        dash_thread = threading.Thread(
            target=collector.app.run_server,
            kwargs={"host": "0.0.0.0", "port": 8050, "debug": False, "use_reloader": False},
            daemon=True
        )
        dash_thread.start()
        dash_app_started = True


@click.command()
@click.option('--modus', '--m', type=int, default=None, help="Startet Test für Klasse direkt.")
@click.option('--dash-app', type=bool, default=None, help="Startet die Dash-App.")
def main(modus, dash_app):
    stop_event = threading.Event()
    try:
            with open("helpers/config.json", "r") as f:
                data = json.load(f)
                turning_offset = data["turning_offset"]
                forward_A = data["forward_A"]
                forward_B = data["forward_B"]
    except:
        print("Keine geeignete Datei config.json gefunden!")
    else:
        print("config.json geladen...")

    while True:
        """Function to select the drive modes
        Args:
            modus (int): The mode that can be choosen by the user
        """
        # >>> Dash-App einmalig abfragen <<<
        if dash_app is None:
            try:
                dash_app = input('dash-app anzeigen? (1 = Ja, 0 = Nein): ').strip() == '1'
            except:
                print('Getroffene Auswahl nicht möglich.')
                quit()

        print('-- FAHRMODI ----------------------------')
        modi = {
            1: 'Vorwärts und Rückwärts',
            2: 'Kreisfahrt mit maximalem Lenkwinkel',
            3: 'Vorwärtsfahrt bis Hindernis',
            4: 'Erkundungstour',
            5: 'Linienverfolgung',
            6: 'Erweiterte Linienverfolgung',
            7: 'Erweiterte Linienverfolgung mit Hinderniserkennung'
        }

        if modus == None or modus == 0:
            print('--' * 20)
            print('Auswahl:')
            for m in modi.keys():
                print('{i} - {name}'.format(i=m, name=modi[m]))
            print('--' * 20)

    
        while modus == None or modus == 0:
            try:
                modus_list = list(modi.keys())
                modus = int(input('Wähle  (Andere Taste für Abbruch): ? '))-1
                modus = modus_list[modus]
                break
            except:
                print('Getroffene Auswahl nicht möglich.')
                quit()

        # while dash_app == None:
        #     try:
        #         dash_app = input('dash-app starten? (0 = Nein, 1 = Ja): ').strip() == '1'
        #         break
        #     except:
        #         print('Getroffene Auswahl nicht möglich.')
        #         quit()

    

        if modus == 1:
            print('Fahrmodus 1 - Vorwärts und Rückwärts:')
            print('Das Auto fährt mit langsamer Geschwindigkeit etwa 3 Sekunden geradeaus, stoppt für etwa 1 Sekunde und fährt dann etwa 3 Sekunden rückwärts.')

            print('BaseCar wird erstellt....')
            try:
                car = BaseCar(turning_offset, forward_A, forward_B)

                print('...Fahrzeug erstellt.')
                print()
                if dash_app:
                    setup_data_collector(car)
                    print(f"dash_app: {dash_app}")
                    time.sleep(1)
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()

            x = input('ACHTUNG! Das Auto wird ein Stück fahren!\n Drücken Sie ENTER zum Start.')
            if x == '':
                car.drive_mode_1(stop_event=stop_event)
                # drive_mode_thread = threading.Thread(target=car.drive_mode_1, daemon=True)
                # drive_mode_thread.start()
                time.sleep(1)
            else:
                print('Abbruch.')
            modus = None
            car.export_log("Mode_1.csv")

            

        if modus == 2:
            print('Fahrmodus 2 - Kreisfahrt mit maximalem Lenkwinkel:')
            print("Das Auto fährt 1 Sekunde geradeaus, dann für 8 Sekunden mit maximalen Lenkwinkel im Uhrzeigersinn und stoppt. " \
                "Dann soll das Auto diesen Fahrplan in umgekehrter Weise abfahren und an den Ausgangspunkt zurückkehren. " \
                    "Die Vorgehensweise soll für eine Fahrt im entgegengesetzten Uhrzeigersinn wiederholt werden.")
            
            print('BaseCar wird erstellt....')
            try:
                car = BaseCar(turning_offset, forward_A, forward_B)
                setup_data_collector(car)
                print('...Fahrzeug erstellt.')
                print()
                if dash_app:
                    setup_data_collector(car)
                    print(f"dash_app: {dash_app}")
                    time.sleep(1)
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()

            x = input('ACHTUNG! Das Auto wird ein Stück fahren!\n Drücken Sie ENTER zum Start.')
            if x == '':
                car.drive_mode_2(stop_event=stop_event)
            else:
                print('Abbruch.')
            modus = None
            car.export_log("Mode_2.csv")

        if modus == 3:
            print('Fahrmodus 3 - Vorwärtsfahrt bis Hindernis:')
            print('Fahren bis ein Hindernis im Weg ist und dann stoppen.')

            print('SonicCar wird erstellt....')
            try:
                car = SonicCar(turning_offset, forward_A, forward_B)
                print('...Fahrzeug erstellt.')
                print()
                if dash_app:
                    print(f"dash_app: {dash_app}")
                    setup_data_collector(car)
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()

            while True:
                try:
                    dist = int(input('Bitte gewünschten Abstand in cm [0-100] eingeben: '))
                    if dist < 0:
                        raise ValueError('keine Zahlen unter 0 eingeben!')
                    elif dist > 100:
                        raise ValueError('keine Zahlen über 100 eingeben!')
                    break
                except Exception as e:
                    print(e)

            x = input('ACHTUNG! Das Auto wird ein Stück fahren!\n Drücken Sie ENTER zum Start.')
            if x == '':
                car.drive_mode_3(dist)
            else:
                print('Abbruch.')
            modus = 0
            car.export_log("Mode_3.csv")

        if modus == 4:
            print('Fahrmodus 4 - Erkundungstour:')
            print('Das Auto soll bei freier Fahrt die Fahrrichtung,' \
                'und optional auch die Geschwindigkeit, variieren. Im Falle eines Hindernisses soll ' \
                    'das Auto die Fahrrichtung ändern und die Fahrt dann fortsetzen. Zur Änderung der ' \
                    'Fahrrichtung ist dabei ein maximaler Lenkwinkel einzuschlagen und rückwärts zu ' \
                    'fahren. Als Ergebnis soll das Auto den hindernsfreien Raum “erkunden”.')

            print('SonicCar wird erstellt....')
            try:
                car = SonicCar(turning_offset, forward_A, forward_B)
                print('...Fahrzeug erstellt.')
                print()
                if dash_app:
                    print(f"dash_app: {dash_app}")
                    setup_data_collector(car)
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()

            while True:
                try:
                    dist = int(input('Bitte gewünschten Abstand in cm [0-100] eingeben: '))
                    if dist < 0:
                        raise ValueError('keine Zahlen unter 0 eingeben!')
                    elif dist > 100:
                        raise ValueError('keine Zahlen über 100 eingeben!')
                    break
                except Exception as e:
                    print(e)

            x = input('ACHTUNG! Das Auto wird ein Stück fahren!\n Drücken Sie ENTER zum Start.')
            if x == '':
                car.drive_mode_4(dist)
            else:
                print('Abbruch.')
            modus = 0
            car.export_log("Mode_4.csv")
        if modus == 5:
            print('Fahrmodus 5 - Linienverfolgung:')
            print('Folgen einer etwas 1,5 bis 2 cm breiten Linie auf dem' \
                    'Boden. Das Auto soll stoppen, sobald das Auto das Ende der Linie erreicht hat. Als Test' \
                    'soll eine Linie genutzt werden, die sowohl eine Rechts‑ als auch eine Linkskurve macht.'\
                    'Die Kurvenradien sollen deutlich größer sein als der maximale Radius, den das Auto ohne' \
                    ' ausgleichende Fahrmanöver fahren kann.')

            print('SensorCar wird erstellt....')
            try:
                car = SensorCar(turning_offset, forward_A, forward_B)
                print('...Fahrzeug erstellt.')
                print()
                if dash_app:
                    print(f"dash_app: {dash_app}")
                    setup_data_collector(car)
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()
            x = input('ACHTUNG! Das Auto wird ein Stück fahren!\n Drücken Sie ENTER zum Start.')
            if x == '':
                try:
                    car.drive_mode_5()
                except KeyboardInterrupt:
                    car.stop()
            else:
                print('Abbruch.')
            modus = 0
            car.export_log("Mode_5.csv")
        if modus == 6:
            print('Fahrmodus 6 - Erweiterte Linienverfolgung:')
            print('Folgen einer Linie, die sowohl eine Rechts- als '\
                    'auch eine Linkskurve macht mit Kurvenradien kleiner als der maximale Lenkwinkel. '\
                    'Diese Linie kann eine eine geschlossen Linie sein, sodass das Auto mehrfache Runden '\
                    'abfahren kann.')

            print('SensorCar wird erstellt....')
            try:
                car = SensorCar(turning_offset, forward_A, forward_B)
                print('...Fahrzeug erstellt.')
                print()
                if dash_app:
                    print(f"dash_app: {dash_app}")
                    setup_data_collector(car)
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()
            modus = 0
            car.export_log("Mode_6.csv")
        if modus == 7:
            print('Fahrmodus 7 - Erweiterte Linienverfolgung mit Hinderniserkennung:')
            print('Kombination von Linienverfolgung per Infrarot‑Sensor und Hinderniserkennung per '\
                    'Ultraschall‑Sensor. Das Auto soll einer Linie folgen bis ein Hindernis erkannt wird und '\
                    'dann anhalten.')

            print('SensorCar wird erstellt....')
            try:
                car = SensorCar(turning_offset, forward_A, forward_B)
                print('...Fahrzeug erstellt.')
                print()
                if dash_app:
                    print(f"dash_app: {dash_app}")
                    setup_data_collector(car)
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()
            modus = 0
            car.export_log("Mode_7.csv")

if __name__ == '__main__':
    main()
