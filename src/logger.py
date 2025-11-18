import os
import csv
import datetime
import pandas as pd

class CarLogger:
    def __init__(self):
        self.data = []
        # Session-ID (Jede Fahrt bekommt eine eigene ID)
        self.session_id = datetime.datetime.now().strftime("%Y-%m-%d_%H:%M:%S")
        self.DISTANCE_FACTOR_M = 1.33 / (30 * 10)  # ≈ 0.00443 m pro Speed·Sekunde
        self.last_timestamp = None

    def log(self, speed=0, angle=0, direction=0):
        now = datetime.datetime.now()
        # Zeitdifferenz seit letztem Log
        if self.last_timestamp is None:
            time_diff = 0
        else:
            time_diff = (now - self.last_timestamp).total_seconds()

        self.last_timestamp = now

        # Distanz berechnen
        distance = abs(speed) * time_diff * self.DISTANCE_FACTOR_M

        self.data.append({
            "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
            "speed": speed,
            "direction": direction,
            "steering_angle": angle,
            "distance_m": distance,
            "session_id": self.session_id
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

    def analyze_all_sessions(self, filename="fahrten.csv"):
        df = pd.read_csv(filename)
        if df.empty:
            return {"gesamt_fahrzeit": 0, "gesamt_strecke": 0, "per_session": {}}

        # Timestamps parsen und sortieren
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.sort_values(["session_id", "timestamp"]).reset_index(drop=True)

        # Gruppieren nach session_id
        gruppen = df.groupby("session_id", sort=False)

        # Zeitdifferenzen innerhalb jeder Session berechnen
        df["time_diff"] = gruppen["timestamp"].diff().dt.total_seconds().fillna(0)

        # Nur Fahrzeit summieren, wenn speed != 0
        df["active_time"] = df["time_diff"].where(df["speed"] != 0, 0)

        # Faktor für echte Strecke (Meter pro Speed·Sekunde)
        DISTANCE_FACTOR = 1.33 / (30 * 10)   # ≈ 0.00443

        # Strecke = |speed| * Zeit * Faktor
        df["distance"] = df["speed"].abs() * df["time_diff"] * DISTANCE_FACTOR

        # KPIs pro Session
        per_session = pd.DataFrame({
            "v_max": gruppen["speed"].apply(lambda s: s.abs().max()),
            "v_min": gruppen["speed"].apply(lambda s: s.abs().min()),
            "v_avg": gruppen["speed"].apply(lambda s: s.abs().mean()),
            "total_distance_m": gruppen["distance"].sum(),
            "total_time": gruppen["active_time"].sum()
        })

        # Gesamtwerte = Summe über alle Sessions
        gesamt_fahrzeit = per_session["total_time"].sum()
        gesamt_strecke = per_session["total_distance_m"].sum()

        return {
            "gesamt_fahrzeit": gesamt_fahrzeit,
            "gesamt_strecke_m": gesamt_strecke,
            "v_max_gesamt": df["speed"].abs().max(),
            "v_min_gesamt": df["speed"].abs().min(),
            "v_avg_gesamt": df["speed"].abs().mean(),
            "per_session": per_session.to_dict(orient="index")  # {session_id: {...}}
        }


