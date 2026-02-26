import os
import csv
from datetime import datetime
import time
from camcar import CamCar

class DataCollector:
    def __init__(self):
        # Fester Speicherort
        base_path = "/home/pi/Desktop/Daten"

        if not os.path.exists(base_path):
            raise ValueError(f"Der Speicherort existiert nicht: {base_path}")

        self.car = CamCar()

        # Unterordner für Bilder
        self.image_dir = os.path.join(base_path, "images")
        os.makedirs(self.image_dir, exist_ok=True)

        # CSV-Datei
        self.csv_path = os.path.join(base_path, "image_log.csv")

        # CSV initialisieren, falls neu
        if not os.path.exists(self.csv_path):
            with open(self.csv_path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "filename", "steering_angle"])

    def capture_and_log(self):
        frame = self.car.frame
        if frame is None:
            print("Keine Kamera erkannt oder kein Frame verfügbar.")
            return

        angle = self.car.steering_angle

        # Zeitstempel 
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        filename = f"{timestamp}_angle_{angle}.jpg"
        filepath = os.path.join(self.image_dir, filename)

        # Bild speichern
        import cv2
        cv2.imwrite(filepath, frame)

        # CSV-Eintrag schreiben
        with open(self.csv_path, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([timestamp, filename, angle])

        #print(f"Gespeichert: {filepath}")


if __name__ == "__main__":
    
    collector = DataCollector()

    try:
        while True:
            collector.capture_and_log()
            time.sleep(1)
    except KeyboardInterrupt:
        print("Aufnahme beendet.")