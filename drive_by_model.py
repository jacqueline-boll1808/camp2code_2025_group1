IMAGE_WIDTH=320                 #width of images to save
IMAGE_HEIGHT=240                #height of images to save
SPEED_LIMIT = 30                #maximum speed to use for the joystick


import json
import time
import numpy as np

from flask import Flask, Response, request
from cv2 import imwrite, putText
from datetime import datetime

from helpers.basisklassen_cam import Camera
from src.basecar import BaseCar

#loading calibration data
calibrated_references = [300, 300, 300, 300, 300]
try:
    with open("helpers/config.json", "r") as f:
        data = json.load(f)
        turning_offset = data["turning_offset"]
        forward_A = data["forward_A"]
        forward_B = data["forward_B"]
except:
    print("Keine geeignete Datei config.json gefunden!")
    turning_offset = 0
    forward_A = 0
    forward_B = 0
else:
    print("config.json geladen...")

# CREATION OF THE CAR & CAMERA
print("-" * 30)
print("CREATION CAR/CAMERA:")
car = BaseCar(turning_offset, forward_A, forward_B)
config_cam = dict(skip_frame=2, buffersize=1, colorspace="bgr", height=IMAGE_HEIGHT, width=IMAGE_WIDTH)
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
import tflite_runtime.interpreter as tflite
interpreter = tflite.Interpreter(model_path="model_cb10.tflite") # path=Pfad zur .tflite Datei
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()
interpreter.allocate_tensors()

def main():
    try:
        start_time = time.time()
        while True:
            # grab an image from the camera
            frame = cam.get_frame()[...,::-1]
            img = np.expand_dims(frame.astype(np.float32), axis=0)
            # Prediction
            interpreter.set_tensor(input_details[0]['index'], img)
            interpreter.invoke()
            output_data = interpreter.get_tensor(output_details[0]['index'])
            angle = int(output_data)
            duration = time.time() - start_time
            fps = 1/duration
            print(f"Winkel: {angle} Duration: {duration*1000:.0f}ms FPS: {fps:.1f}" )
            start_time = time.time()
            car.drive(angle, SPEED_LIMIT)
    except KeyboardInterrupt:
        car.drive(0,0)
        print("...detected CTRL+C")
        print("Exit...")

if __name__ == '__main__':
    main()