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

config_h = [0, 180]
config_v = [0,255]
config_s = [0,255]
crop_h = [0, 1]
crop_w = [0, 1]
lines = None

def generate_stream():
    global crop_h, crop_w, lines
    while True:
        frame = cam_car.frame
        if frame is not None:
            resized = cv2.resize(frame, None, fx = 0.5, fy = 0.5)
            h, w, _ = resized.shape
            resized = resized[int(crop_h[0]*h):int(crop_h[1]*h),int(crop_w[0]*w):int(crop_w[1]*w) :]
            if lines is not None:
                for line in lines: 
                    x1, y1, x2, y2 = line[0]
                    cv2.line(resized, (x1, y1), (x2, y2), (0,255,0), 1)
            #resized = cv2.resize(resized, None, fx = 0.5, fy = 0.5)
            _, frame_as_jpeg_unfiltered = cv2.imencode(".jpeg", resized)
            frame_in_bytes = frame_as_jpeg_unfiltered.tobytes()
            frame_as_string = (b'--frame\r\n'
                        b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n')
            yield frame_as_string


def calibrate_filter():
    global lines
    while True:
        frame = cam_car.frame
        if frame is not None:
            resized = cv2.resize(frame, None, fx = 0.5, fy = 0.5)
            hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
            h, w, _ = hsv.shape
            hsv = hsv[int(crop_h[0]*h):int(crop_h[1]*h), int(crop_w[0]*w):int(crop_w[1]*w):]
            filtered = cv2.inRange(hsv, np.array([config_h[0], config_s[0], config_v[0]]), np.array([config_h[1], config_s[1], config_v[1]]))
            median_blurred = cv2.medianBlur(filtered, 13)
            edges = cv2.Canny(median_blurred, 100,200)
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold = 20, minLineLength=20, maxLineGap=10)
            _, frame_as_jpeg = cv2.imencode(".jpeg", edges)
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

# -----------------------------
# NAVIGATION BAR
# -----------------------------
navbar = dbc.NavbarSimple(
    brand="Camp2Code Gruppe 1",
    brand_href="#",
    color="primary",
    dark=True,
    children=[
        dbc.NavItem(dbc.NavLink("🏠", href="http://localhost:8055")),
        dbc.NavItem(dbc.NavLink("Projektphase 1", href="http://localhost:8051")),
    ],
    className="mb-4"
)

app.layout = dbc.Container([
    navbar,
    dbc.Row([
        dbc.Col([
            html.H1("Filterkalibrierung"),
            html.H2("Filtereinstellungen für HSV"),
            html.P("", id="settings"),
            html.Div(html.Img(src="/filter_calibrate")),
            dcc.RangeSlider(id="slider-h", min=0, max=180, allowCross = False),
            html.P("Bitte den Slider für den gewünschten H-Filter anpassen"),
            dcc.RangeSlider(id="slider-s", min=0, max=255, allowCross = False),
            html.P("Bitte den Slider für den gewünschten S-Filter anpassen"),
            dcc.RangeSlider(id="slider-v", min=0, max=255, allowCross = False),
            html.P("Bitte den Slider für den gewünschten V-Filter anpassen")
        ]),
        dbc.Col([
            html.H2("Bildzuschnitt"),
            html.Div(html.Img(src="/video_stream")),
            html.H4("Bildausschnitt oben/unten"),
            dcc.RangeSlider(id="slider-crop-h", min=0, max =1, allowCross = False),
            html.H4("Bildausschnitt links/rechts"),
            dcc.RangeSlider(id="slider-crop-w", min=0, max =1, allowCross = False),
            html.P("Bitte die Slider für den gewünschten Bildausschnitt anpassen")
        ],
        width=6),
    ]),
    dbc.Row([
        dbc.Col([
            html.Button('Einstellungen speichern', id='save-values', n_clicks=0)
        ])
    ])
])

@app.callback(
    Output("settings", "children"),
    Input("slider-h", "value"),
    Input("slider-s", "value"),
    Input("slider-v", "value"),
    Input("slider-crop-h", "value"),
    Input("slider-crop-w", "value"),
)
def update_p(value_h, value_s, value_v, value_crop_h, value_crop_w):
    global config_h, config_s, config_v, crop_h, crop_w
    return_value = f"H-Filter: {value_h}, S-Filter: {value_s}, V-Filter: {value_v}"
    if value_h is not None: 
        config_h = value_h 
    if value_s is not None:
        config_s = value_s
    if value_v is not None:  
        config_v = value_v
    if value_crop_h is not None:
        crop_h = value_crop_h
    if value_crop_w is not None: 
        crop_w = value_crop_w
    return return_value

# @app.callback(
#     Input("save-values", "n-clicks")
# )
# def save_values(n_clicks):
#     #function to save settings
#     pass


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False)
