import threading
import time

from src.camcar import CamCar
from src.dash_app import start_dash

car = CamCar("http://192.168.0.44:8080/?action=stream")

dash_thread = threading.Thread(target=start_dash, daemon=True)
dash_thread.start()

while True:
    print("Angle:", car.get_angle(), "VP:", car.get_vp())
    time.sleep(0.2)