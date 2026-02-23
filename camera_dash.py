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

config_h = None
config_v = None
config_s = None
crop = None

def generate_stream():
    global config_h, config_v, config_s, crop
    while True:
        frame = cam_car.frame
        if frame is not None:
            resized = cv2.resize(frame, None, fx = 0.3, fy = 0.3)
            if crop is not None:
                h, w, _ = resized.shape
                resized = resized[int(crop[0]*h):int(crop[1]*h), :]

                _, frame_as_jpeg_unfiltered = cv2.imencode(".jpeg", resized)
                frame_in_bytes = frame_as_jpeg_unfiltered.tobytes()
                frame_as_string = (b'--frame\r\n'
                            b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n')
                yield frame_as_string


def calibrate_filter():
    while True:
        frame = cam_car.frame
        if frame is not None:
            resized = cv2.resize(frame, None, fx = 0.5, fy = 0.5)
            hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
            if config_h is not None and config_s is not None and config_v is not None:
                filtered = cv2.inRange(hsv, np.array([config_h[0], config_s[0], config_v[0]]), np.array([config_h[1], config_s[1], config_v[1]]))
                if crop is not None:
                    h, w = filtered.shape
                    filtered = filtered[int(crop[0]*h):int(crop[1]*h), :]
                _, frame_as_jpeg = cv2.imencode(".jpeg", filtered)
                frame_in_bytes = frame_as_jpeg.tobytes()
                frame_as_string = (b'--frame\r\n'
                        b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n')
                yield frame_as_string
            else:
                _, frame_as_jpeg = cv2.imencode(".jpeg", hsv)

                frame_in_bytes = frame_as_jpeg.tobytes()
                frame_as_string = (b'--frame\r\n'
                        b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n')
                
                yield frame_as_string

@server.route("/video_stream")
def video_stream():
    return Response(generate_stream(), mimetype='multipart/x-mixed-replace; boundary=frame')

@server.route("/filter_calibrate")
def filter_calibrate():
    return Response(calibrate_filter(), mimetype='multipart/x-mixed-replace; boundary=frame')

app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("Filterkalibrierung"),
            html.P("", id="settings"),
            html.Div(html.Img(src="/filter_calibrate")),
            dcc.RangeSlider(id="slider-h", min=0, max=180),
            dcc.RangeSlider(id="slider-s", min=0, max=255),
            dcc.RangeSlider(id="slider-v", min=0, max=255),
        ]),
        dbc.Col([
            html.Div(html.Img(src="/video_stream")),
            dcc.RangeSlider(id="slider-crop", min=0, max =1)
        ],
        width=6)
    ])
])

@app.callback(
    Output("settings", "children"),
    Input("slider-h", "value"),
    Input("slider-s", "value"),
    Input("slider-v", "value"),
    Input("slider-crop", "value")
)
def update_p(value_h, value_s, value_v, value_crop):
    global config_h, config_s, config_v, crop
    return_value = f"Die Einstelungen sind: {value_h}, {value_s}, {value_v}"
    config_h = value_h 
    config_s = value_s 
    config_v = value_v
    crop = value_crop
    return return_value


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False)
