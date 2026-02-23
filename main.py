"""
    Information: main programm for project phase 2
    File name: main.py
    Author: Stephan Augustyniak, Patrick Nardone, Christian Bauer, Jacqueline Boll, Tobias Brandenburg, Michael Dornseifer
    Date created: 2025-02-23
    Date last modified: 2025-xx-xx
    Python Version: 3.7
    Usage: call python3 main.py
"""
import click
import json

from src.basecar import *
# from src.soniccar import *
# from src.sensorcar import *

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


   

if __name__ == '__main__':
    main()
