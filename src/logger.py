import csv
import time

class CarLogger:
    def __init__(self):
        self.data = []

    def log(self, speed, direction, angle, distance):
        self.data.append({
            "timestamp": time.time(),
            "speed": speed,
            "direction": direction,
            "steering_angle": angle, 
            "distance": distance
        })

    def save_csv(self, filename="fahrten.csv"):
        with open(filename, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self.data[0].keys())
            writer.writeheader()
            writer.writerows(self.data)