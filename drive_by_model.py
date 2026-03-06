IMAGE_WIDTH=320                 #width of images to save
IMAGE_HEIGHT=240                #height of images to save
SPEED_LIMIT = 30                #maximum speed to use for the joystick


import json
from statistics import mean
import time
import numpy as np

from helpers.basisklassen_cam import Camera
from helpers.basecar import BaseCar

import tflite_runtime.interpreter as tflite

# CREATION OF THE CAR & CAMERA
print("-" * 30)
print("CREATION CAR/CAMERA:")
car = BaseCar()
config_cam = dict(skip_frame=1, buffersize=1, colorspace="rgb", height=IMAGE_HEIGHT, width=IMAGE_WIDTH)
cam = Camera(**config_cam)
cam.recording = False

# check if camera is working
try:
    testFrame = cam.get_frame()
except:
    hasCam = False
finally:
    if testFrame is not None:
        hasCam = True
    else:
        hasCam = False
if hasCam:
    print("- Camera available.")
    CameraStateStr = "off"
else:
    print(" - Camera NOT available!")
    CameraStateStr = "not available"
print("Car bereit")

# Modell laden
interpreter = tflite.Interpreter(model_path="model_cb10.tflite") # path=Pfad zur .tflite Datei
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()
interpreter.allocate_tensors()

def main():
    durations = []
    drive_durations = []
    fpss = []
    try:
        start_time = time.time()
        car.drive(SPEED_LIMIT, 1)
        while True:
            # grab an image from the camera
            frame = cam.get_frame()
            img = np.expand_dims(frame.astype(np.float32), axis=0)
            # Prediction
            interpreter.set_tensor(input_details[0]['index'], img)
            interpreter.invoke()
            output_data = interpreter.get_tensor(output_details[0]['index'])
            angle = int(output_data)
            duration = time.time() - start_time
            durations.append(duration)
            fps = 1/duration
            fpss.append(fps)
            #print(f"Winkel: {angle} Duration: {duration*1000:.0f}ms FPS: {fps:.1f}" )
            drive_start_time = time.time()
            car.steering_angle = angle
            drive_duration = time.time() - drive_start_time
            drive_durations.append(drive_duration)
            start_time = time.time()
    except KeyboardInterrupt:
        car.stop()
        print("...detected CTRL+C")
        mean_duration = mean(durations)
        mean_drive_duration = mean(drive_durations)
        mean_fps = mean(fpss)
        print(f"mean duration: {mean_duration*1000:.0f}ms mean drive duration: {mean_drive_duration*1000:.0f}ms mean FPS:{mean_fps:.2f}")
        print("Exit...")

if __name__ == '__main__':
    main()