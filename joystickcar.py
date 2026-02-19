from src.basecar import *

import os
#fake video device for pygame to avoid error message about missing video device
os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

try:
    car = BaseCar(0, 0, 0)
    print('...Fahrzeug erstellt.')
    print()
except Exception as e:
    print("FEHLER: Fahrzeug konnte nicht erstellt werden!")
    print(e)
    quit()

def main():
    pygame.init()
    joysticks = []
    clock = pygame.time.Clock()
    keepPlaying = True

    # for al the connected joysticks
    for i in range(0, pygame.joystick.get_count()):
        # create an Joystick object in our list
        joysticks.append(pygame.joystick.Joystick(i))
        # initialize the appended joystick (-1 means last array item)
        joysticks[-1].init()
        # print a statement telling what the name of the controller is
        print ("Detected joystick "),joysticks[-1].get_name(),"'"

    last_direction = 0
    last_speed = 0



    while keepPlaying:
        clock.tick(60)
        for event in pygame.event.get():
            if event.type == pygame.JOYAXISMOTION:
                x_axis_id = 0
                y_axis_id = 1

                x_axis = joysticks[0].get_axis(x_axis_id)
                y_axis = joysticks[0].get_axis(y_axis_id)

                direction = int(90 + x_axis * 45)
                speed = int(-y_axis*100)

                if ((last_direction != direction) or (last_speed != speed)):
                    drive(direction, speed)
                    #print(f"X: {x_axis:>6.3f} Y: {y_axis:>6.3f} direction: {direction} speed: {speed}")

                last_direction = direction
                last_speed = speed

def drive(direction: int, speed: int):
    print(f"direction: {direction} speed: {speed}")
    car.drive(direction, speed)

if __name__ == '__main__':
    main()