from src.camcar import CamCar
from dash import Dash, html, dcc, Input, Output
import dash_bootstrap_components as dbc
from flask import Flask, Response
import cv2
from helpers.basisklassen_cam import Camera
import json
import os

# Globale Variablen für Kalibrierung
calibration_step = 0
background_ref = None
line_ref = None
needs_calibration = True

# Globale Zustände
running = False
current_mode = None
drive_finished_message = "" 
input_distance = 20 # default threshold distance for ultrasonic sensors
df = None
df_live = None
# Get path of dash app to load json
dirpath = os.path.dirname(os.path.abspath(__file__))
path = dirpath+"/helpers/config.json"

try:
    with open(path, "r") as f:
        data = json.load(f)
        turning_offset = data["turning_offset"]
        forward_A = data["forward_A"]
        forward_B = data["forward_B"]
        calibrated_references = data["calibrated_references"]
        background_threshold = data["background_threshold"]
        steering_multiplier = data["steering_multiplier"]
        cam = Camera()
except:
    print("Keine geeignete Datei config.json gefunden, Verwendung von Default-Werten!")
    turning_offset = 0
    forward_A = 0
    forward_B = 0
    calibrated_references = [300, 300, 300, 300, 300]
    background_threshold = 0.9
    steering_multiplier = 1.3
    cam = Camera()
else:
    print("config.json geladen...")

car = CamCar(turning_offset, forward_A, forward_B, references_high = calibrated_references, background_threshold=background_threshold, steering_multiplier=steering_multiplier, cam = cam)

external_stylesheets = [dbc.themes.DARKLY]
server = Flask(__name__)

app = Dash(external_stylesheets=external_stylesheets, server=server)

@server.route("/test")
def unterseite_test():
    return "Hier ist die zweite Seite"

@server.route("/video_stream")
def video_stream():
    return Response(car.generate_stream(), mimetype='multipart/x-mixed-replace; boundary=frame')


app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("Hallo Projektphase"),
            html.P("Test", id='test'),
            html.Div(html.Img(src="/video_stream"))
        ]),
    dbc.Col([  
        dcc.RangeSlider(id='slider-h', max=180, min=0),
        dcc.RangeSlider(id='slider-s', max=255, min=0),
        dcc.RangeSlider(id='slider-v', max=255, min=0)
        ],    width= 6)
    ]),
])

@app.callback(
    Output('test', 'children'),
    Input('slider-h', 'value'),
    Input('slider-s', 'value'),
    Input('slider-v', 'value')
)

def update_p(value_h, value_s, value_v):
    return_value = f"Die Einstellungen sind: {value_h, value_s, value_v}"
    return return_value

if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True, use_reloader=False)