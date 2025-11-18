import threading
from src.basecar import BaseCar
from helpers.dash_data_collector import DataCollector
import time

def main():
    try:
        car = BaseCar()
        collector = DataCollector(car=car, interval=1.0)

        # Thread für DataCollector.run()
        collector_thread = threading.Thread(target=collector.run, daemon=True)
        collector_thread.start()
        time.sleep(1)

        # Thread für Dash-App
        dash_thread = threading.Thread(target=collector.app.run_server, kwargs={"debug": False}, daemon=True)
        dash_thread.start()
        time.sleep(1)

        # Thread für Drive Mode
        drive_mode_thread = threading.Thread(target=car.drive_mode_1, daemon=True)
        drive_mode_thread.start()
        drive_mode_thread.join()
        dash_thread.join()

    except KeyboardInterrupt:
        print("Programm beendet.")

if __name__ == "__main__":
    main()
