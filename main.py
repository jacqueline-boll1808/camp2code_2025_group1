"""
    Information: main programm for project phase 1
    File name: main.py
    Author: Stephan Augustyniak, Patrick Nardone, Christian Bauer, Jacqueline Boll, Tobias Brandenburg, Michael Dornseifer
    Date created: 2025-11-11
    Date last modified: 2025-11-19
    Python Version: 3.7
    Usage: call python3 main.py
"""
import click
import json

from src.basecar import *
from src.soniccar import *
from src.sensorcar import *

# Set up Logger
logging.basicConfig(
    filename="drive_recorder.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

@click.command()
@click.option('--modus', '--m', type=int, default=None, help="Startet Test für Klasse direkt.")
def main(modus):
    calibrated_references = [300, 300, 300, 300, 300]
    try:
        with open("helpers/config.json", "r") as f:
            data = json.load(f)
            turning_offset = data["turning_offset"]
            forward_A = data["forward_A"]
            forward_B = data["forward_B"]
            calibrated_references = data["calibrated_references"]
            background_threshold = data["background_threshold"]
            steering_multiplier = data["steering_multiplier"]
    except:
        print("Keine geeignete Datei config.json gefunden!")
        turning_offset = 0
        forward_A = 0
        forward_B = 0
        calibrated_references = [300, 300, 300, 300, 300]
        background_threshold = 0.9
        steering_multiplier = 1.3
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

        if modus == 1:
            print('Fahrmodus 1 - Vorwärts und Rückwärts:')
            print('Das Auto fährt mit langsamer Geschwindigkeit etwa 3 Sekunden geradeaus, stoppt für etwa 1 Sekunde und fährt dann etwa 3 Sekunden rückwärts.')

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
                car.drive_mode_1()
            else:
                print('Abbruch.')
            modus = 0
            car.export_log("Mode_1.csv")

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
            car.export_log("Mode_2.csv")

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
                car = SensorCar(turning_offset, forward_A, forward_B, references_high=calibrated_references, background_threshold = background_threshold, steering_multiplier=steering_multiplier)
                print('...Fahrzeug erstellt.')
                print()
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()
            if car.has_default_references():
                car.cali_references()
                calibrated_references = car.references_high
            x = input('Fahrzeg bitte auf den Anfang der Linie stellen...!\n Drücken Sie ENTER zum Start.')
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
                car = SensorCar(turning_offset, forward_A, forward_B, references_high=calibrated_references, background_threshold=background_threshold, steering_multiplier=steering_multiplier)
                print('...Fahrzeug erstellt.')
                print()
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()
            if car.has_default_references():
                car.cali_references()
                calibrated_references = car.references_high
            x = input('Fahrzeg bitte auf den Anfang der Linie stellen...!\n Drücken Sie ENTER zum Start.')
            if x == '':
                try:
                    car.drive_mode_6()
                except KeyboardInterrupt:
                    car.stop()
            else:
                print('Abbruch.')
            modus = 0
            car.export_log("Mode_6.csv")
        if modus == 7:
            print('Fahrmodus 7 - Erweiterte Linienverfolgung mit Hinderniserkennung:')
            print('Kombination von Linienverfolgung per Infrarot‑Sensor und Hinderniserkennung per '\
                    'Ultraschall‑Sensor. Das Auto soll einer Linie folgen bis ein Hindernis erkannt wird und '\
                    'dann anhalten.')

            print('SensorCar wird erstellt....')
            try:
                car = SensorCar(turning_offset, forward_A, forward_B, references_high=calibrated_references, background_threshold=background_threshold, steering_multiplier=steering_multiplier)
                print('...Fahrzeug erstellt.')
                print()
            except Exception as e:
                print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
                print(e)
                quit()
            if car.has_default_references():
                car.cali_references()
                calibrated_references = car.references_high
            x = input('Fahrzeg bitte auf den Anfang der Linie stellen...!\n Drücken Sie ENTER zum Start.')
            if x == '':
                try:
                    car.drive_mode_7()
                except KeyboardInterrupt:
                    car.stop()
            else:
                print('Abbruch.')
            modus = 0
            car.export_log("Mode_7.csv")

if __name__ == '__main__':
    main()
