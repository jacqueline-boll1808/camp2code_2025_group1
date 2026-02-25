#!/usr/bin/env python3
# run_camcar_3.py

import threading
import time
from pathlib import Path
from datetime import datetime

from src.dash_app_3 import start_dash, server, CAR


# ----------------------------------------
# MANUAL DRIVE THREAD (kontinuierlicher Stream)
# ----------------------------------------
manual_drive_stop = threading.Event()

def manual_drive_worker():
    """
    Sende kontinuierlich CAR.drive(), solange manual_override True ist.
    """
    while not manual_drive_stop.is_set():
        try:
            if CAR.manual_override:
                CAR.drive(
                    angle=CAR.manual_angle,
                    speed=CAR.manual_speed
                )
        except Exception as e:
            print("[MANUAL] Fehler:", e)
        time.sleep(0.03)   # ca. 33 Hz
        

manual_thread = threading.Thread(target=manual_drive_worker, daemon=True)
manual_thread.start()


# ----------------------------------------
# APP STARTEN
# ----------------------------------------
if __name__ == "__main__":
    print("[MAIN] Starte Dash auf Port 8050 …")
    try:
        start_dash()
    finally:
        print("[MAIN] Stoppe Manual-Drive-Thread …")
        manual_drive_stop.set()
        manual_thread.join(timeout=2.0)
        print("[MAIN] Shutdown komplett.")