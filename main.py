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
import logging
import threading
from helpers.dash_datacollector import DataCollector

from src.basecar import *
from src.soniccar import *

# Starten der Dash-App in einem eigenen Thread
dash_thread = threading.Thread(target=dash_app.run_dash)

def export_log(car: BaseCar):
    print("export_log... ")
    #print("last values collected from datalogger: ")
    #print(car.driving_dataframe.tail(10))

    # DataFrame als String ins Log schreiben
    logging.info("\n" + car.driving_dataframe.to_string(index=False))
    car.driving_dataframe.to_csv("driving_dataframe.csv")

@click.command()
@click.option('--modus', '--m', type=int, default=None, help="Startet Test für Klasse direkt.")
def main(modus):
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
        print('-- FAHRMODI ----------------------------')
        modi = {
            1: 'Vorwärts und Rückwärts',
            2: 'Kreisfahrt mit maximalem Lenkwinkel',
            3: 'Vorwärtsfahrt bis Hindernis',
            4: 'Erkundungstour',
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

    

        if modus == 1:
            print('Fahrmodus 1 - Vorwärts und Rückwärts:')
            print('Das Auto fährt mit langsamer Geschwindigkeit etwa 3 Sekunden geradeaus, stoppt für etwa 1 Sekunde und fährt dann etwa 3 Sekunden rückwärts.')

            print('BaseCar wird erstellt....')
  
            try:
                car = BaseCar(turning_offset, forward_A, forward_B)
                collector = DataCollector(car=car, interval=1.0)
                print('...Fahrzeug erstellt.')
                time.sleep(1)
                        # Thread für DataCollector.run()
                collector_thread = threading.Thread(target=collector.run, daemon=True)
                collector_thread.start()
                time.sleep(1)

                # Thread für Dash-App
                #dash_thread = threading.Thread(target=collector.app.run_server, kwargs={"debug": False}, daemon=True)
                dash_thread = threading.Thread(target=collector.app.run_server, kwargs={"host": "0.0.0.0", "port": 8060,"debug": False}, daemon=True)
                dash_thread.start()
                time.sleep(1)

                # Thread für Drive Mode
                drive_mode_thread = threading.Thread(target=car.drive_mode_1, daemon=True)
                #drive_mode_thread.start()
                time.sleep(1)
                
                x = input('ACHTUNG! Das Auto wird ein Stück fahren!\n Drücken Sie ENTER zum Start.')
                if x == '':
                    drive_mode_thread.start()
                else:
                    print('Abbruch.')
                
                modus = 0
                export_log(car)

                # Warten bis Threads fertig
                drive_mode_thread.join()
                dash_thread.join()

                
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()


            

        if modus == 2:
            print('Fahrmodus 2 - Kreisfahrt mit maximalem Lenkwinkel:')
            print("Das Auto fährt 1 Sekunde geradeaus, dann für 8 Sekunden mit maximalen Lenkwinkel im Uhrzeigersinn und stoppt. " \
                "Dann soll das Auto diesen Fahrplan in umgekehrter Weise abfahren und an den Ausgangspunkt zurückkehren. " \
                    "Die Vorgehensweise soll für eine Fahrt im entgegengesetzten Uhrzeigersinn wiederholt werden.")
            
            print('BaseCar wird erstellt....')
            try:
                car = BaseCar(turning_offset, forward_A, forward_B)
                print('...Fahrzeug erstellt.')
                print()
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()

            x = input('ACHTUNG! Das Auto wird ein Stück fahren!\n Drücken Sie ENTER zum Start.')
            if x == '':
                car.drive_mode_2()
            else:
                print('Abbruch.')
            modus = 0

        if modus == 3:
            print('Fahrmodus 3 - Vorwärtsfahrt bis Hindernis:')
            print('Fahren bis ein Hindernis im Weg ist und dann stoppen.')

            print('SonicCar wird erstellt....')
            try:
                car = SonicCar(turning_offset, forward_A, forward_B)
                print('...Fahrzeug erstellt.')
                print()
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

        if modus == 4:
            #dash_thread.start()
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


if __name__ == '__main__':
    main()
