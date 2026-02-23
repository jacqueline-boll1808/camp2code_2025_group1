# run_camcar_2.py

import threading
import time
from src.dash_app_2 import start_dash
from src.camcar_2 import CamCar

car = CamCar()  # optional parallel für Logging etc.

dash_thread = threading.Thread(target=start_dash, daemon=True)
dash_thread.start()

while True:
    print("Frame verfügbar:", car.get_raw_frame() is not None)
    time.sleep(1)