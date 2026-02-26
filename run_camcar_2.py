# run_camcar_2.py

import time
from src.dash_app_2 import start_dash, CAR   # DIE eine Instanz aus Dash nutzen

if __name__ == "__main__":
    # Warm-up: auf erstes Frame warten (max. 5s)
    # t0 = time.time()
    # while CAR.get_raw_frame() is None and time.time() - t0 < 5:
    #     time.sleep(0.05)

    # print("Frame verfügbar:", CAR.get_raw_frame() is not None)

    # Dash starten
    start_dash()