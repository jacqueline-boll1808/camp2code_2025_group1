import dash
from dash import html, dcc, Input, Output, State
import dash_bootstrap_components as dbc
import json
import os
import time
import threading
import cv2
import numpy as np
from flask import Flask, Response
import tflite_runtime.interpreter as tflite

from src.opencvcar import OpenCvCar

# Get path of dash app to load json
dirpath = os.path.dirname(os.path.abspath(__file__))
path = dirpath + "/helpers/config.json"
data = {}
try:
    with open(path, "r") as f:
        data = json.load(f)
        turning_offset = data["turning_offset"]
        forward_A = data["forward_A"]
        forward_B = data["forward_B"]   
        filter_h = data["filter_h"]
        filter_s = data["filter_s"]
        filter_v = data["filter_v"]
        thresh_line = data["thresh_line"]
        thresh_edge = data["thresh_edge"]
        max_line_gap = data["max_line_gap"]
        min_line = data["min_line"]
        crop_h = data["crop_h"]
        crop_w = data["crop_w"]
except:
    print("Keine geeignete Datei config.json gefunden, Verwendung von Default-Werten!")
    turning_offset = 0
    forward_A = 0
    forward_B = 0  
    filter_h = [0,180]
    filter_s = [0,255]
    filter_v = [0,255]
    thresh_line = 20
    thresh_edge = [0,255]
    max_line_gap = 10
    min_line = 20
    crop_h = [0,1]
    crop_w = [0,1]
else:
    print("config.json geladen...")



server = Flask(__name__)
external_stylesheets = [dbc.themes.DARKLY]
app = dash.Dash(__name__, external_stylesheets=external_stylesheets, server=server)

# GLOBALS
speed = 40
speed_deep = 40
running = False
mode_deep = False
mode_cv = False
model_read = False
frame = None
interpreter = None
input_details = None
output_details = None
model_path = ""

opencv_car = OpenCvCar(turning_offset, forward_A, forward_B, flag_calibrated=True,
                       filter_h = filter_h, filter_s=filter_s, filter_v=filter_v, crop_h = crop_h,
                       crop_w=crop_w, min_len_line=min_line, max_line_gap=max_line_gap, line_thresh=thresh_line, edge=thresh_edge)

def drive_thread_loop() -> None:
    """
    Thread for starting OpenCv driving.
    Reads latest frame from video stream and applies filters set in config for openCv Car.
    """
    global running, speed, mode_deep, speed_deep, mode_cv, frame, model_read, interpreter, input_details, output_details

    while True:
        frame = opencv_car.frame
        if running:
            if frame is None:
                time.sleep(0.05)
                continue
            if mode_cv:
                frame_copy = frame.copy()
                median_blurred, _ = opencv_car.compute_filters(frame_copy)
                _, lines = opencv_car.get_lines(median_blurred)
                steering_angle = opencv_car.calculate_angle_with_lines(lines)
                opencv_car.drive(steering_angle, speed) 
            elif mode_deep and model_read:
                img = np.expand_dims(frame.astype(np.float32), axis=0)
                # Prediction
                interpreter.set_tensor(input_details[0]['index'], img)
                interpreter.invoke()
                output_data = interpreter.get_tensor(output_details[0]['index'])
                angle = int(output_data)
                opencv_car.drive(angle, speed_deep)
        else:
            if opencv_car.speed != 0:
                opencv_car.stop(True)    

        time.sleep(0.1)

def generate_stream():
    global frame
    while True: 
        if frame is None: 
            time.sleep(0.05)
            continue
        resized = cv2.resize(frame, None, fx=0.5, fy=0.5)
        _, frame_as_jpeg_unfiltered = cv2.imencode(".jpeg", resized)
        frame_in_bytes = frame_as_jpeg_unfiltered.tobytes()
        frame_as_string = (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n'
        )
        yield frame_as_string

@server.route("/video_stream")
def video_stream():
    return Response(generate_stream(), mimetype='multipart/x-mixed-replace; boundary=frame')

# -----------------------------
# NAVIGATION BAR
# -----------------------------
navbar = dbc.NavbarSimple(
    brand="Camp2Code Gruppe 1",
    brand_href="#",
    color="primary",
    dark=True,
    children=[
        dbc.NavItem(dbc.NavLink("🏠", href="http://localhost:8050")),
        dbc.NavItem(dbc.NavLink("Projektphase 1", href="http://localhost:8051")),
        dbc.NavItem(dbc.NavLink("Kalibrierung Kamerafilter", href="http://localhost:8053")),
    ],
    className="mb-4"
)

# -----------------------------
# LAYOUT
# -----------------------------
app.layout = dbc.Container(
    [
        navbar,
        html.Div(id="dummy-div", style={"display":"none"}),
        dbc.Row([
            dbc.Col(
                dbc.Card(
                    [
                        dbc.CardHeader(html.H4("Projektphase 2 OpenCV Car")),
                        dbc.CardBody(
                            [
                                html.P("Livebild der Kamera:"),

                                html.Div(
                                    html.Img(
                                        src="/video_stream",
                                        style={
                                            "maxWidth": "100%",
                                            "borderRadius": "8px",
                                            "border": "1px solid #444",
                                            "boxShadow": "0 0 12px rgba(0,0,0,0.5)"
                                        }
                                    ),
                                    style={"textAlign": "center", "marginTop": "20px"}
                                ),
                                html.P("Gewünschte Geschwindigkeit einstellen: "),
                                dcc.Slider(0, 100, 5,
                                        value=40,
                                        id='speed-slider'
                                ),
                                # ---------------- Buttons ----------------
                                html.H5("Steuerung"),
                                dbc.Row(
                                    [
                                        dbc.Col(
                                            html.Button(
                                                html.Div(
                                                    [
                                                        html.Div(
                                                            "",
                                                            style={
                                                                "width": "22px",
                                                                "height": "22px",
                                                                "borderRadius": "50%",
                                                                "backgroundColor": "green",
                                                                "marginRight": "10px"
                                                            }
                                                        ),
                                                        html.Span("START", style={"fontSize": "18px", "fontWeight": "bold"})
                                                    ],
                                                    style={"display": "flex", "alignItems": "center", "justifyContent": "center"}
                                                ),
                                                id="start_button",
                                                n_clicks=0,
                                                style={
                                                    "width": "180px",
                                                    "borderRadius": "12px",
                                                    "padding": "10px",
                                                    "cursor": "pointer"
                                                }
                                            ),
                                            md=4
                                        ),
                                        dbc.Col(
                                            html.Button(
                                                [
                                                    html.Div(
                                                        "",
                                                        style={
                                                            "width": "22px",
                                                            "height": "22px",
                                                            "borderRadius": "50%",
                                                            "backgroundColor": "red",
                                                            "marginRight": "10px"
                                                        }
                                                    ),
                                                    html.Span("STOP", style={"fontSize": "18px", "fontWeight": "bold"})
                                                ],
                                                id="stop_button",
                                                style={
                                                    "display": "flex",
                                                    "alignItems": "center",
                                                    "justifyContent": "center",
                                                    "width": "180px",
                                                    "borderRadius": "12px",
                                                    "padding": "10px",
                                                    "cursor": "pointer"
                                                }
                                            ),
                                            md=4
                                        ),
                                    ],
                                    className="mb-4"
                                ),
                        ])
                    ],
                    className="mb-4"
                ),
                md=6
            ),
            dbc.Col(
                dbc.Card(
                    [
                        dbc.CardHeader(html.H4("Projektphase 2 DeepCar")),
                        dbc.CardBody(
                            [
                                html.P("Gewünschte Geschwindigkeit für Fahren mit neuronalem Netz einstellen: "),
                                dcc.Slider(0, 100, 5,
                                        value=40,
                                        id='speed-slider-deep'
                                ),
                                # ---------------- Eingabe Modellname ----------------
                                html.H5("Eingabe Modellname"),
                                dbc.Row(dcc.Input(
                                        id="model-input",
                                        type="text",
                                        placeholder="model.tflite",
                                        style={
                                            "height": "50px",
                                            "fontSize": "18px",
                                            "padding": "10px",
                                            "borderRadius": "12px",
                                            "border": "1px solid #aaa",
                                            "width": "100%"
                                        }
                                    ), className="mb-4"),
                                # ---------------- Buttons ----------------
                                html.H5("Steuerung"),
                                dbc.Row(
                                    [
                                        dbc.Col(
                                            html.Button(
                                                html.Div(
                                                    [
                                                        html.Div(
                                                            "",
                                                            style={
                                                                "width": "22px",
                                                                "height": "22px",
                                                                "borderRadius": "50%",
                                                                "backgroundColor": "green",
                                                                "marginRight": "10px"
                                                            }
                                                        ),
                                                        html.Span("START", style={"fontSize": "18px", "fontWeight": "bold"})
                                                    ],
                                                    style={"display": "flex", "alignItems": "center", "justifyContent": "center"}
                                                ),
                                                id="start_button_deep",
                                                n_clicks=0,
                                                disabled=True,
                                                style={
                                                    "width": "180px",
                                                    "borderRadius": "12px",
                                                    "padding": "10px",
                                                    "cursor": "pointer"
                                                }
                                            ),
                                            md=4
                                        ),
                                        dbc.Col(
                                            html.Button(
                                                [
                                                    html.Div(
                                                        "",
                                                        style={
                                                            "width": "22px",
                                                            "height": "22px",
                                                            "borderRadius": "50%",
                                                            "backgroundColor": "red",
                                                            "marginRight": "10px"
                                                        }
                                                    ),
                                                    html.Span("STOP", style={"fontSize": "18px", "fontWeight": "bold"})
                                                ],
                                                id="stop_button_deep",
                                                disabled=True,
                                                style={
                                                    "display": "flex",
                                                    "alignItems": "center",
                                                    "justifyContent": "center",
                                                    "width": "180px",
                                                    "borderRadius": "12px",
                                                    "padding": "10px",
                                                    "cursor": "pointer"
                                                }
                                            ),
                                            md=4
                                        ),
                                        dbc.Col(
                                            html.Button(
                                                [
                                                    html.Div(
                                                        "",
                                                        style={
                                                            "width": "22px",
                                                            "height": "22px",
                                                            "borderRadius": "50%",
                                                            "backgroundColor": "yellow",
                                                            "marginRight": "10px"
                                                        }
                                                    ),
                                                    html.Span("READ MODEL", style={"fontSize": "18px", "fontWeight": "bold"})
                                                ],
                                                id="btn-read-model",
                                                style={
                                                    "display": "flex",
                                                    "alignItems": "center",
                                                    "justifyContent": "center",
                                                    "width": "180px",
                                                    "borderRadius": "12px",
                                                    "padding": "10px",
                                                    "cursor": "pointer"
                                                }
                                            ),
                                            md=4
                                        ),
                                    ],
                                    className="mb-4"
                                ),
                        ])
                    ],
                    className="mb-4"
                ),
                md=6
            )
        ])
    ],
    fluid=True
)

@app.callback(
        Output("start_button_deep", "disabled"),
        Output("stop_button_deep", "disabled"),
        Input("btn-read-model", "n_clicks"),
        State("model-input", "value"),
        prevent_initial_call = True
)
def enable_deep_buttons(n_clicks, value):
    global model_read, interpreter, input_details, output_details, model_path
    if n_clicks>0:
        model_path = value
        if ".tflite" not in model_path:
            model_path = model_path + ".tflite"
        try:
            interpreter = tflite.Interpreter(model_path=model_path) # path=Pfad zur .tflite Datei
            input_details = interpreter.get_input_details()
            output_details = interpreter.get_output_details()
            interpreter.allocate_tensors()
            model_read = True
            return False, False
        except:
            print("Fehler beim Lesen des Modells, Fahren mit CNN nicht möglich.")
            model_read = False
            return True, True
    else:
        return True, True

# -----------------------------
# START DRIVING
# -----------------------------

@app.callback(
    Output("dummy-div","children", allow_duplicate= True),
    Input("start_button", "n_clicks"), prevent_initial_call = True
)
def start_opencv_drive(n_clicks: int)->str:
    """Sets running for driving thread to true on button click

    Args:
        n_clicks (int): number of clicks on start button

    Returns:
        str: empty string
    """
    global running, mode_cv
    if n_clicks > 0:
        running = True
        mode_cv = True
        return ""

# -----------------------------
# STOP DRIVING
# -----------------------------

@app.callback(
    Output("dummy-div","children", allow_duplicate= True),
    Input("stop_button", "n_clicks"),  prevent_initial_call = True
)
def stop_opencv_drive(n_clicks: int)->str:
    """Sets running to False for driving thread on button click.

    Args:
        n_clicks (int): number of clicks on stop button

    Returns:
        str: empty string
    """
    global running, mode_cv
    if n_clicks > 0:
        running = False
        mode_cv = False
        return ""
    
@app.callback(
    Output("dummy-div", "children", allow_duplicate=True),
    Input("speed-slider", "value"),
    prevent_initial_call=True
)
def set_speed(value: int)->str:
    """Sets speed for driving thread on slider value.

    Args:
        value (int): value set on slider

    Returns:
        str: empty string
    """
    global speed
    speed = value
    return ""

# -----------------------------
# START DRIVING
# -----------------------------

@app.callback(
    Output("dummy-div","children", allow_duplicate= True),
    Input("start_button_deep", "n_clicks"), 
    prevent_initial_call = True
)
def start_deep_drive(n_clicks: int)->str:
    """Sets running for driving thread to true on button click

    Args:
        n_clicks (int): number of clicks on start button

    Returns:
        str: empty string
    """
    global running, mode_deep
    if n_clicks > 0:
        running = True
        mode_deep = True
        return ""

# -----------------------------
# STOP DRIVING DEEP
# -----------------------------

@app.callback(
    Output("dummy-div","children", allow_duplicate= True),
    Input("stop_button_deep", "n_clicks"),  
    prevent_initial_call = True
)
def stop_deep_drive(n_clicks: int)->str:
    """Sets running to False for driving thread on button click.

    Args:
        n_clicks (int): number of clicks on stop button

    Returns:
        str: empty string
    """
    global running, mode_deep
    if n_clicks > 0:
        running = False
        mode_deep = False
        return ""
    
@app.callback(
    Output("dummy-div", "children", allow_duplicate=True),
    Input("speed-slider-deep", "value"),
    prevent_initial_call=True
)
def set_speed(value: int)->str:
    """Sets speed for driving thread on slider value.

    Args:
        value (int): value set on slider

    Returns:
        str: empty string
    """
    global speed_deep
    speed_deep = value
    return ""

# @app.callback(
#     Output("start_button", "disabled", allow_duplicate=True),
#     Output("stop_button", "disabled", allow_duplicate=True),
#     Input("status", "children")
#     prevent_initial_call=True
# )
# def toggle_buttons(status: str, value: int) -> tuple:
#     """
#     Toggle disable of start and stop button depending status

#     Args:
#         status (str): String read from status

#     Returns:
#         tuple (bool, bool): Disabled bool for start and stop button 
#     """
#     if status is None:
#         return False, True, False

#     if "Starte" in status:
#         return True, False, True  # Start disabled, Stop enabled, Cali disabled 
#     if "gestoppt" in status:
#         return False, True, False  # Start enabled, Stop disabled, Cali enabled 
#     if "beendet" in status:
#         return False, True, False  # Start enabled, Stop disabled, Cali enbled
#     if value not in (0,100):
#         return True, True, False  # Start disabled, Stop disabled, Cali enabled 

#     return False, True, False

# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    threading.Thread(target=drive_thread_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=8052, debug=False)
