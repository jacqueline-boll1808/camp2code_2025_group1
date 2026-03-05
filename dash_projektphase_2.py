import dash
from dash import html, dcc, Input, Output, State
import dash_bootstrap_components as dbc
import json
import os
import time
import threading
import cv2
import requests
import numpy as np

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

running = False
mode_deep = False
mode_cv = False

external_stylesheets = [dbc.themes.DARKLY]
app = dash.Dash(__name__, external_stylesheets=external_stylesheets)
speed = 30
speed_deep = 30

opencv_car = OpenCvCar(turning_offset, forward_A, forward_B, flag_calibrated=True,
                       filter_h = filter_h, filter_s=filter_s, filter_v=filter_v, crop_h = crop_h,
                       crop_w=crop_w, min_len_line=min_line, max_line_gap=max_line_gap, line_thresh=thresh_line, edge=thresh_edge)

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
                                        src="http://localhost:8053/video_stream",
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

latest_frame = None

def stream_reader()->None:
    """
    Reads video stream from port 8053 and converts it to an openCv frame.

    Returns:
        None
    """
    global latest_frame
    try:
        stream = requests.get(
            "http://localhost:8053/video_stream",
            stream=True
        )

        bytes_data = b""

        for chunk in stream.iter_content(chunk_size=1024):
            bytes_data += chunk
            a = bytes_data.find(b'\xff\xd8')
            b = bytes_data.find(b'\xff\xd9')

            if a != -1 and b != -1:
                jpg = bytes_data[a:b+2]
                bytes_data = bytes_data[b+2:]

                frame = cv2.imdecode(
                    np.frombuffer(jpg, dtype=np.uint8),
                    cv2.IMREAD_COLOR
                )

                latest_frame = frame
    except:
        return None

def drive_thread_loop() -> None:
    """
    Thread for starting OpenCv driving.
    Reads latest frame from video stream and applies filters set in config for openCv Car.
    """
    global running, latest_frame, speed, mode_deep, speed_deep, mode_cv

    while True:
        if running:
            if latest_frame is None:
                time.sleep(0.05)
                continue
            if mode_cv:
                frame = latest_frame.copy()
                median_blurred, _ = opencv_car.compute_filters(frame)
                _, lines = opencv_car.get_lines(median_blurred)
                steering_angle = opencv_car.calculate_angle_with_lines(lines)
                opencv_car.drive(steering_angle, speed) 
            elif mode_deep:
                pass
        else:
            if opencv_car.speed != 0:
                opencv_car.stop(True)    

        time.sleep(0.1)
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
    global running
    if n_clicks > 0:
        running = True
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
    global running
    if n_clicks > 0:
        running = False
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
    Input("start_button_deep", "n_clicks"), prevent_initial_call = True
)
def start_opencv_drive(n_clicks: int)->str:
    """Sets running for driving thread to true on button click

    Args:
        n_clicks (int): number of clicks on start button

    Returns:
        str: empty string
    """
    global running
    if n_clicks > 0:
        running = True
        return ""

# -----------------------------
# STOP DRIVING DEEP
# -----------------------------

@app.callback(
    Output("dummy-div","children", allow_duplicate= True),
    Input("stop_button_deep", "n_clicks"),  prevent_initial_call = True
)
def stop_opencv_drive(n_clicks: int)->str:
    """Sets running to False for driving thread on button click.

    Args:
        n_clicks (int): number of clicks on stop button

    Returns:
        str: empty string
    """
    global running
    if n_clicks > 0:
        running = False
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
    threading.Thread(target=stream_reader, daemon=True).start()
    threading.Thread(target=drive_thread_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=8052, debug=False)
