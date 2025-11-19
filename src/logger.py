"""
CarLogger-Modul

Dieses Modul stellt die Klasse CarLogger bereit, die Fahrdaten protokolliert,
in CSV-Dateien speichert und Kennzahlen (KPIs) über alle Sessions berechnet.

Konfiguration:
    - distance_factor_m: Basiswert für die Distanzberechnung (aus config.json)
"""

import os
import csv
import datetime
import pandas as pd
import json


class CarLogger:
    """
    Logger-Klasse für Fahrdaten.

    Aufgaben:
        - Protokollierung von Geschwindigkeit, Lenkwinkel, Richtung und Distanz
        - Speicherung der Daten in CSV-Dateien
        - Analyse aller Sessions zur Berechnung von KPIs

    Attribute:
        data (list): Gesammelte Fahrdaten als Liste von Dicts.
        session_id (str): Eindeutige ID pro Fahrt (Zeitstempel).
        DISTANCE_FACTOR_M (float): Faktor zur Distanzberechnung (Meter pro Speed·Sekunde).
        last_timestamp (datetime): Zeitpunkt des letzten Log-Eintrags.
    """

    def __init__(self, config="src/helpers/config.json"):
        """
        Initialisiert den Logger und lädt Konfigurationswerte.

        Args:
            config (str): Pfad zur Konfigurationsdatei.
        """
        self.data = []
        self.session_id = datetime.datetime.now().strftime("%Y-%m-%d_%H:%M:%S")
        self.last_timestamp = None

        # Konfiguration laden
        with open(config, "r") as f:
            cfg = json.load(f)

        # Basiswert aus config.json (z. B. 1.33)
        base_factor = cfg.get("distance_factor_m", 1.33)
        # Umrechnung auf Meter pro Speed·Sekunde
        self.DISTANCE_FACTOR_M = base_factor / (30 * 10)

    def log(self, speed=0, angle=0, direction=0):
        """
        Protokolliert einen Fahrdatensatz.

        Args:
            speed (int): Geschwindigkeit (-100 bis 100).
            angle (int): Lenkwinkel.
            direction (int): Fahrtrichtung (1 = vorwärts, -1 = rückwärts, 0 = stillstand).
        """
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
        """
        Speichert die gesammelten Fahrdaten in einer CSV-Datei.

        Args:
            filename (str): Name der CSV-Datei.
            append (bool): True = anhängen, False = überschreiben.
        """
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
        """
        Analysiert alle Sessions und berechnet KPIs.

        Args:
            filename (str): Name der CSV-Datei mit Fahrdaten.

        Returns:
            dict: Kennzahlen (KPIs) gesamt und pro Session.
        """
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

        # Strecke = |speed| * Zeit * Faktor
        df["distance"] = df["speed"].abs() * df["time_diff"] * self.DISTANCE_FACTOR_M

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
            "per_session": per_session.to_dict(orient="index")
        }
