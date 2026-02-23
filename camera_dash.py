from dash import Dash, html, dcc, Input, Output
import dash_bootstrap_components as dbc
from flask import Flask, Response
import cv2
import numpy as np
import json
import os

from src.camcar import CamCar

external_stylesheets = [dbc.themes.DARKLY]
server = Flask(__name__)

# Get path of dash app to load json
dirpath = os.path.dirname(os.path.abspath(__file__))
path = dirpath+"/helpers/config.json"

try:
    with open(path, "r") as f:
        data = json.load(f)
        turning_offset = data["turning_offset"]
        forward_A = data["forward_A"]
        forward_B = data["forward_B"]
except:
    print("Keine geeignete Datei config.json gefunden, Verwendung von Default-Werten!")
    turning_offset = 0
    forward_A = 0
    forward_B = 0
else:
    print("config.json geladen...")

cam_car = CamCar(turning_offset, forward_A, forward_B)

app = Dash(external_stylesheets=external_stylesheets, server=server)


def generate_stream():
    while True:
        frame = cam_car.frame
        
        resized = cv2.resize(frame, None, fx = 0.5, fy = 0.5)
        hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
        filtered = cv2.inRange(hsv, np.array([90, 0, 0]), np.array([120,200,200]))
        h, w = filtered.shape
        cropped = filtered[int(0.2*h):int(0.85*h), :]
        _, frame_as_jpeg = cv2.imencode(".jpeg", cropped)
        frame_in_bytes = frame_as_jpeg.tobytes()

        frame_as_string = (b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n')
        
        yield frame_as_string


@server.route("/video_stream")
def video_stream():
    return Response(generate_stream(), mimetype='multipart/x-mixed-replace; boundary=frame')

app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("Hallo Projektphase"),
            html.P("Test", id="test"),
            html.Div(html.Img(src="/video_stream"))
        ]),
        dbc.Col([
            dcc.RangeSlider(id="slider-h", min=0, max=180),
            dcc.RangeSlider(id="slider-s", min=0, max=255),
            dcc.RangeSlider(id="slider-v", min=0, max=255),
        ],
        width=6)
    ])
])

@app.callback(
    Output("test", "children"),
    Input("slider-h", "value"),
    Input("slider-s", "value"),
    Input("slider-v", "value"),
)
def update_p(value_h, value_s, value_v):
    return_value = f"Die Einstelungen sind: {value_h}, {value_s}, {value_v}"
    return return_value


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False)
