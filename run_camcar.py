import time
import threading

from src.camcar import CamCar
from src.dash_app import start_dash   # Dash-Starter importieren


def main():
    # Kamera starten
    car = CamCar("http://192.168.0.44:8080/?action=stream")

    # Dash App in separatem Thread starten
    dash_thread = threading.Thread(target=start_dash, daemon=True)
    dash_thread.start()

    print("Dash wurde gestartet: http://<raspi-ip>:8050")

    # Hauptloop
    while True:
        angle = car.get_angle()
        vp = car.get_vp()

        print("Angle:", angle, "VP:", vp)

        time.sleep(0.2)


if __name__ == "__main__":
    main()