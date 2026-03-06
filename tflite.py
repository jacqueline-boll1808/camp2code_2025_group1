import os
#fake video device for pygame to avoid error message about missing video device
os.environ["SDL_VIDEODRIVER"] = "dummy"
import json
import time
import os.path
import os
import numpy as np

import cv2 as cv2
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
    turning_offset = -15
    forward_A = 0
    forward_B = 0
else:
    print("config.json geladen...")

# CREATION OF THE CAR & CAMERA
print("-" * 30)
print("CREATION CAR/CAMERA:")
car = BaseCar()
config_cam = dict(skip_frame=2, buffersize=1, colorspace="bgr", height=480, width=640)
cam = Camera(**config_cam)
cam.recording = False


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
interpreter = tflite.Interpreter(model_path = "live_model_tflite.tflite")
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()
interpreter.allocate_tensors()

def main():
    try:
        start_time = time.time()
        while True:
            # grab an image from the camera
            frame = cam.get_frame()
            new_img = cv2.resize(frame,(224,224))
            img = np.expand_dims(new_img.astype(np.float32), axis=0)
            img /= 255

            # Prediction# Hier muss nur für new_img das Bild übergeben werden, der Rest des Codes sollte nicht verändert werdeninterpreter.set_tensor(input_details[0]['index'], new_img)
            interpreter.set_tensor(input_details[0]['index'], img)
            interpreter.invoke() 
            output_data = interpreter.get_tensor(output_details[0]['index'])
            angle = int(output_data)
            car.drive(angle, 25)
    except KeyboardInterrupt:
        car.drive(0,0)
        print("...detected CTRL+C")
        print("Exit...")    

if __name__ == '__main__':
    main()
