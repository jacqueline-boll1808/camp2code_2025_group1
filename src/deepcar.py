import os
import cv2
import numpy as np
import re
#import tensorflow as tf
from src.opencvcar import OpenCvCar
#from tensorflow.keras.models import Sequential
#from tensorflow.keras.layers import Conv2D, Flatten, Dense, Lambda, Cropping2D
import tflite_runtime.interpreter as tflite

class DeepCar(OpenCvCar):
    def __init__(self, turning_offset=0, forward_A=0, forward_B=0):
        super().__init__(turning_offset, forward_A, forward_B)
        
        # self.turning_offset = turning_offset
        # self.forward_A = forward_A
        # self.forward_B = forward_B
        # self.flag_calibrated = flag_calibrated
        # self.filter_h = filter_h
        # self.filter_s = filter_s
        # self.filter_v = filter_v
        # self.crop_h = crop_h
        # self.crop_w = crop_w
        # self.min_len_line = min_len_line
        # self.max_line_gap = max_line_gap
        # self.line_thresh = line_thresh
        # self.edge = edge

        #self.drive_stop_flag = True  # zum Stoppen der Schleifen
    
    @property
    def flag_calibrated(self):
        return True

    @flag_calibrated.setter
    def flag_calibrated(self, value):
        self._flag_calibrated = value

    def angle_from_name(self):
        image_folder = "images/"
        images = []
        angles = []

        pattern = re.compile(r'[A](\d{1,3})')

        for fname in os.listdir(image_folder):
            if fname.endswith(".png") or fname.endswith(".jpg"):
                match = pattern.search(fname)
                if match:
                    angle = int(match.group(1))  # Nur die Zahl
                else:
                    continue  # kein Winkel gefunden → skip

                img_path = os.path.join(image_folder, fname)
                img = cv2.imread(img_path)
                if img is None:
                    continue  # Problem mit Bild lesen
                #img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                #img = cv2.resize(img, (200, 66))  # PilotNet Standard

                images.append(img)
                angles.append(angle)

        images = np.array(images, dtype=np.float32) / 255.0  # Normalisierung 0-1
        angles = np.array(angles, dtype=np.float32)

        return images, angles
    
    # def training_neuronales_netz(self, images, angles):
    #     self.model = Sequential([
    #         Conv2D(24, (5,5), strides=(2,2), activation="relu",
    #                     input_shape=(66, 200, 3)),  # <-- 3 Kanäle für RGB
    #         Flatten(),
    #         Dense(50, activation="relu"),
    #         Dense(1)
    #     ])

    #     self.model.compile(
    #         optimizer="adam",
    #         loss="mse")
        
    #     #for img, angle in zip(images, angles):
    #     self.model.fit(images, angles, epochs=10)
    #     return self.model

    def model_ergebnis(self, image):
        #prediction = self.model.predict(image)
        # Modell laden
        interpreter = tflite.Interpreter(model_path='src/TFLite_Modell copy 2.tflite')
        interpreter.allocate_tensors()

        input_details = interpreter.get_input_details()
        output_details = interpreter.get_output_details()

        # Testbild laden
        #test = cv2.imread("images/IMG_DRC_2648b665_20260302_12-42-01_0000_S030_A090.jpg")
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image = cv2.resize(image, (200, 66))
        image = image / 255.0
        image = np.expand_dims(image, axis=0).astype(np.float32)

        # Vorhersage
        interpreter.set_tensor(input_details[0]['index'], image)
        interpreter.invoke()
        prediction = interpreter.get_tensor(output_details[0]['index'])
        print("Raw prediction:", prediction)
        prediction = prediction[0][0] * 45 + 90
        #prediction = 180 - prediction
        print("Converted:", prediction)
        return prediction
    




