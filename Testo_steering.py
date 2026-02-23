import time

from src.basecar import *
from src.soniccar import SonicCar


#car1 = BaseCar()
car1 = SonicCar()

car1.drive(90)
time.sleep(2)
car1.drive(135)
time.sleep(2)
car1.drive(45)
time.sleep(2)
car1.drive(90)