import os
import csv
import datetime
import pandas as pd

class CarLogger:
    def __init__(self):
        self.data = []

    def log(self, speed=0, angle=0, direction=0, distance=0):
        self.data.append({
            "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "speed": speed,
            "direction": direction,
            "steering_angle": angle,
            "distance": distance
        })

    def save_csv(self, filename="fahrten.csv", append=True):
        if not self.data:
            return
        
        mode = "a" if append else "w"
        file_exists = os.path.isfile(filename)
        file_empty = not file_exists or os.path.getsize(filename) == 0
        
        with open(filename, mode, newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self.data[0].keys())
            if file_empty:
                writer.writeheader()
            writer.writerows(self.data)

        print(f"Fahrdaten gespeichert in {filename}")

    def analyze_csv(self, filename="fahrten.csv"):
        df = pd.read_csv("fahrten.csv")
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df["time_diff"] = df["timestamp"].diff().dt.total_seconds().fillna(0)
        df["distance"] = df["speed"].abs() * df["time_diff"]

        return {
            "v_max": df["speed"].max(),
            "v_min": df["speed"].min(),
            "v_avg": df["speed"].abs().mean(),
            "total_distance": df["distance"].sum(),
            "total_time": df["time_diff"].sum()
        }
