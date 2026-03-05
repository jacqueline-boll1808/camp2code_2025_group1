
import cv2
import numpy as np
import tflite_runtime.interpreter as tflite

# Modell laden
interpreter = tflite.Interpreter(model_path='src/TFLite_Modell copy.tflite')
interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

# Testbild laden
test = cv2.imread("images/IMG_DRC_2648b665_20260302_12-42-01_0000_S030_A090.jpg")
test = cv2.cvtColor(test, cv2.COLOR_BGR2RGB)
test = cv2.resize(test, (200, 66))
test = test / 255.0
test = np.expand_dims(test, axis=0).astype(np.float32)

# Vorhersage
interpreter.set_tensor(input_details[0]['index'], test)
interpreter.invoke()
prediction = interpreter.get_tensor(output_details[0]['index'])
print("Vorhersage:", prediction)