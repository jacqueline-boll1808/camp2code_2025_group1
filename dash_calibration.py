from dash import Dash, html, dcc, Input, Output, State
import dash_bootstrap_components as dbc
from flask import Flask, Response
import dash_daq as daq
import cv2
import numpy as np
import json
import os
import math

from src.opencvcar import OpenCvCar

external_stylesheets = [dbc.themes.DARKLY]
server = Flask(__name__)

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
except:
    print("Keine geeignete Datei config.json gefunden, Verwendung von Default-Werten!")
    turning_offset = 0
    forward_A = 0
    forward_B = 0
else:
    print("config.json geladen...")

opencv_car = OpenCvCar(turning_offset, forward_A, forward_B)

app = Dash(external_stylesheets=external_stylesheets, server=server)

config_h = [0, 180]
config_v = [0, 255]
config_s = [0, 255]
crop_h = [0, 1]
crop_w = [0, 1]
config_edge = [0, 255]
config_thresh_line = 20
config_min_line = 20
config_max_gap = 10
lines = None
state_toggle = False
config_blocksize_h = 351
config_blocksize_s = 351
config_blocksize_v = 351
config_constant_h = 2
config_constant_s = 2
config_constant_v = 2


def generate_stream():
    global crop_h, crop_w, lines
    while True:
        frame = opencv_car.frame
        if frame is not None:
            resized = cv2.resize(frame, None, fx=0.5, fy=0.5)
            h, w, _ = resized.shape

            resized = resized[
                int(crop_h[0] * h):int(crop_h[1] * h),
                int(crop_w[0] * w):int(crop_w[1] * w)
            ]

            if lines is not None:
                for line in lines:
                    x1, y1, x2, y2 = line[0]
                    cv2.line(resized, (x1, y1), (x2, y2), (0, 255, 0), 1)

            _, frame_as_jpeg_unfiltered = cv2.imencode(".jpeg", resized)
            frame_in_bytes = frame_as_jpeg_unfiltered.tobytes()
            frame_as_string = (
                b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n'
            )
            yield frame_as_string


def calibrate_filter():
    global lines, config_edge, config_thresh_line, config_min_line, config_max_gap, state_toggle
    while True:
        frame = opencv_car.frame
        if frame is not None:
            resized = cv2.resize(frame, None, fx=0.5, fy=0.5)
            if state_toggle:
                median_blurred , hsv = opencv_car.compute_filters(resized, config_h, config_s, config_v, crop_h, crop_w)
                mask = opencv_car.adaptive_filter(hsv, median_blurred, config_blocksize_h, config_constant_h, config_blocksize_s, config_constant_s, config_blocksize_v, config_constant_v)
            else:
                mask, _ = opencv_car.compute_filters(resized, config_h, config_s, config_v, crop_h, crop_w)
            edges, lines = opencv_car.get_lines(mask, config_edge, config_thresh_line, config_min_line, config_max_gap)

            _, frame_as_jpeg = cv2.imencode(".jpeg", edges)
            frame_in_bytes = frame_as_jpeg.tobytes()
            frame_as_string = (
                b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n'
            )
            yield frame_as_string


def calibrate_filter_contours():
    global state_toggle, config_h, config_s, config_v, crop_h, crop_w
    global config_blocksize_h, config_constant_h, config_blocksize_s, config_constant_s
    global config_blocksize_v, config_constant_v

    while True:
        frame = opencv_car.frame
        if frame is not None:
            
            resized = cv2.resize(frame, None, fx=0.5, fy=0.5)
            # -----------------------------
            # Maske berechnen
            # -----------------------------
            if state_toggle:
                median_blurred, hsv = opencv_car.compute_filters(
                    resized, config_h, config_s, config_v, crop_h, crop_w
                )
                mask = opencv_car.adaptive_filter(
                    hsv, median_blurred,
                    blocksize_h=config_blocksize_h, constant_h=config_constant_h,
                    blocksize_s=config_blocksize_s, constant_s=config_constant_s,
                    blocksize_v=config_blocksize_v, constant_v=config_constant_v
                )
            else:
                mask, _ = opencv_car.compute_filters(
                    resized, config_h, config_s, config_v, crop_h, crop_w
                )

            # -----------------------------
            # Konturen finden und auf Frame zeichnen
            # -----------------------------
            contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

            filtered_contours = []
            for cnt in contours:
                area = cv2.contourArea(cnt)
                #print(f"Contour area: {area}, min_area: {opencv_car.min_area}")
                if area < opencv_car.min_area:
                    continue
                rect = cv2.minAreaRect(cnt)
                rw, rh = rect[1]
                length = math.sqrt(rw**2 + rh**2)
                #print(f"Length: {length}, min_length: {opencv_car.min_length}")
                if length < opencv_car.min_length:
                    continue
                ratio = min(rw,rh)/max(rw,rh)
                #print(f"Ratio: {ratio}, max_ratio: {opencv_car.max_ratio}")
                if ratio > opencv_car.max_ratio:
                    continue
                filtered_contours.append(cnt)

            display_frame = resized.copy()
            cv2.drawContours(display_frame, contours, -1, (0, 255, 0), 2)  # grün, Dicke 2 
            # -----------------------------
            # Frame für Streaming vorbereiten
            # -----------------------------
            _, frame_as_jpeg = cv2.imencode(".jpeg", display_frame)
            frame_in_bytes = frame_as_jpeg.tobytes()
            frame_as_string = (
                b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n'
            )
            yield frame_as_string

@server.route("/video_stream")
def video_stream():
    return Response(generate_stream(), mimetype='multipart/x-mixed-replace; boundary=frame')


@server.route("/filter_calibrate")
def filter_calibrate():
    return Response(calibrate_filter_contours(), mimetype='multipart/x-mixed-replace; boundary=frame')


navbar = dbc.NavbarSimple(
    brand="Camp2Code Gruppe 1",
    brand_href="#",
    color="primary",
    dark=True,
    children=[
        dbc.NavItem(dbc.NavLink("🏠", href="http://localhost:8050")),
        dbc.NavItem(dbc.NavLink("Projektphase 1", href="http://localhost:8051")),
        dbc.NavItem(dbc.NavLink("Projektphase 2", href="http://localhost:8052")),
    ],
    className="mb-4"
)

line_thresh_input = html.Div([
    html.P("Bitte eine Zahl für den Schwellwert der Linienerkennung angeben"),
    dbc.Input(id="input-thresh", placeholder="20", type="number", style={"width": "25%"})
])

min_line_input = html.Div([
    html.P("Bitte eine Zahl für die minimale Linienlänge angeben"),
    dbc.Input(id="input-min-line", placeholder="20", type="number", style={"width": "25%"})
])

max_line_gap_input = html.Div([
    html.P("Bitte eine Zahl für die maximale Linienlücke angeben"),
    dbc.Input(id="input-max-gap", placeholder="10", type="number", style={"width": "25%"})
])

app.layout = dbc.Container([
    navbar,
        dbc.Row([
                # ---------------- Bildzuschnitt ----------------
            dbc.Col(
                dbc.Card([
                    dbc.CardHeader(html.H4("Bildzuschnitt")),
                        dbc.CardBody([
                            html.P("Bitte Slider für Bildausschnitt einstellen!"),
                                dbc.Row([
                                    dbc.Col(
                                        dcc.RangeSlider(
                                            id="slider-crop-h",
                                            min=0,
                                            max=1,
                                            value=[0, 1],
                                            allowCross=False,
                                            vertical=True,
                                            verticalHeight=300
                                            ),
                                            width="auto",
                                            style={"padding": "0", "margin": "0"}
                                        ),
                                        dbc.Col(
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
                                                    style={"textAlign": "center"}
                                                    ),
                                                    width=True
                                                )]),
                                                html.Br(),
                                                    dcc.RangeSlider(
                                                        id="slider-crop-w",
                                                        min=0,
                                                        max=1,
                                                        value=[0, 1],
                                                        allowCross=False
                                                        ),
                                                        html.Br(),
                                                            line_thresh_input,
                                                            min_line_input,
                                                            max_line_gap_input,
                                                            html.Br(),
                                                                dbc.Button(
                                                                    "Linieneinstellung übernehmen",
                                                                    id="btn-line-thresh",
                                                                    n_clicks=0,
                                                                    color="success",
                                                                    className="me-2"
                                                                    ),
                                                                    html.P("", id="status-thresh")
                                                                ])],
                                                                    className="mb-4"
                                                            ),
                                                            md=6
                                                        ),

                # ---------------- Filterkalibrierung ----------------
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader(html.H4("Filterkalibrierung")),
                                dbc.CardBody([
                                    dbc.Row([
                                        dbc.Col(
                                            html.P("Bitte die Slider auf die gewünschten Werte einstellen!")
                                            ), 
                                        dbc.Col(
                                            html.Div(
                                                dbc.Checklist(
                                                    id="adaptive-switch",
                                                    options=[{"label": "", "value": "on"}],
                                                    value=[],
                                                    switch=True,
                                                    inline=True,
                                                    style={"margin": "0"}
                                                ),
                                                style={
                                                    "width": "60px",
                                                    "display": "flex",
                                                    "justifyContent": "flex-start",
                                                    "alignItems": "center"
                                                }
                                            ),
                                            width="auto",
                                            style={
                                                "display": "flex",
                                                "alignItems": "center",
                                                "padding": "0 6px 3px 0",
                                                "margin": "0"
                                            }
                                        ),
                                        dbc.Col(
                                            html.Div(
                                                html.Span(
                                                    id="adaptive-label",
                                                    children="non-adaptive",
                                                    style={
                                                        "fontSize": "18px",
                                                        "paddingLeft": "5px",
                                                        "textAlign": "left"
                                                    }
                                                ),
                                                style={
                                                    "minWidth": "120px",
                                                    "display": "flex",
                                                    "alignItems": "center"
                                                }
                                            ),
                                            width="auto"
                                        ), 
                                    ],
                                    justify="end",
                                    style={
                                        "display": "flex",
                                        "alignItems": "center",
                                        "marginBottom": "10px"
                                    }
                                
                                ),
 
                                    html.Div(
                                        html.Img(
                                            src="/filter_calibrate",
                                            style={
                                                "maxWidth": "100%",
                                                "borderRadius": "8px",
                                                "border": "1px solid #444",
                                                "boxShadow": "0 0 12px rgba(0,0,0,0.5)"
                                            }
                                        ),
                                        style={"textAlign": "center", "marginBottom": "15px"}
                                    ),
        html.P(id="dummy-div", style={"display": "none"}), # dummy for callbacks with nothing to return
                                    dbc.Row([
                html.P("Bitte gewünschte Block Size eingeben.", id="p-block-size", style={"display": "none"}),
                                        dbc.Input(
                                        id="input-block-size-h",
                                        placeholder="351",
                                        type="number",
                                        style={"display": "none", "width": "25%"}
                                    ),

                                        dbc.Input(id="input-block-size-s", placeholder="351", type="number", style={"display":"none", "width": "25%"}),
                dbc.Input(id="input-block-size-v", placeholder="351", type="number", style={"display":"none", "width": "25%"})
            ]),
            dbc.Row([
                html.P("Bitte gewünschte Constant eingeben.", id="p-constant", style={"display":"none"}),
                                        dbc.Input(
                                        id="input-constant-adaptive-h",
                                        placeholder="2",
                                        type="number",
                                        style={"display":"none", "width": "25%"}),
                dbc.Input(id="input-constant-adaptive-s", placeholder="2", type="number", style={"display":"none", "width": "25%"}),
                dbc.Input(id="input-constant-adaptive-v", placeholder="2", type="number", style={"display":"none", "width": "25%"})
            ]),
            dbc.Button('Adaptive Filtereinstellungen speichern',id="btn-set-adaptive", n_clicks = 0, style={"display": "none"}
                                    ),

                                    html.P("H-Filter", id="p-h-filter"),
                                    dcc.RangeSlider(
                                        id="slider-h",
                                        min=0,
                                        max=180,
                                        value=[0, 180],
                                        allowCross=False
                                    ),

                                    html.P("S-Filter", id="p-s-filter"),
                                    dcc.RangeSlider(
                                        id="slider-s",
                                        min=0,
                                        max=255,
                                        value=[0, 255],
                                        allowCross=False
                                    ),

                                    html.P("V-Filter", id="p-v-filter"),
                                    dcc.RangeSlider(
                                        id="slider-v",
                                        min=0,
                                        max=255,
                                        value=[0, 255],
                                        allowCross=False
                                    ),

                                    html.P("Kantenschwellwert", id="p-edge"),
                                    dcc.RangeSlider(
                                        id="slider-edge",
                                        min=0,
                                        max=255,
                                        value=[0, 255],
                                        allowCross=False
                                    ),
                                ]
                            )
                        ],
                        className="mb-4"
                    ),
                    md=6
                )
            ]
        ),

        # Lade- & Speichern/-Button unten
        dbc.Row([
            dbc.Col([
                dbc.Button(
                    "Einstellungen laden",
                    id="btn-load-values",
                    n_clicks=0,
                    color="primary"
                )],
                width="auto"
            ),
            dbc.Col([
                dbc.Button(
                    "Einstellungen speichern",
                    id="btn-save-values",
                    n_clicks=0,
                    color="primary"
                )],
                width="auto"
            ),
            html.P("", id="status-save")
            ]
        )],
    fluid=True
)


@app.callback(
    Output("adaptive-label", "children"), 
    Input("adaptive-switch", "value")
)
def update_label(value): 
    if "on" in value: 
        return "adaptive" 
    return "non-adaptive"


@app.callback(
    Output("input-block-size-h", "style"),
    Output("input-constant-adaptive-h", "style"),
    Output("input-block-size-s", "style"),
    Output("input-constant-adaptive-s", "style"),
    Output("input-block-size-v", "style"),
    Output("input-constant-adaptive-v", "style"),
    Output("p-block-size", "style"),
    Output("p-constant", "style"),
    Output("btn-set-adaptive", "style"),
    Input("adaptive-switch","value")
)
def switch_adaptive(value):
    global state_toggle
    if "on" in value:
        state_toggle = True
        return (
                {"display":"block", "width": "25%"}, 
                {"display":"block", "width": "25%"},
                {"display":"block", "width": "25%"}, 
                {"display":"block", "width": "25%"},
                {"display":"block", "width": "25%"}, 
                {"display":"block", "width": "25%"}, 
                {"display":"block"},
                {"display":"block"},
                {"display":"block"})
    else:
        state_toggle = False
        return ( 
                {"display":"none", "width": "25%"}, 
                {"display":"none", "width": "25%"},
                {"display":"none", "width": "25%"}, 
                {"display":"none", "width": "25%"},
                {"display":"none", "width": "25%"}, 
                {"display":"none", "width": "25%"}, 
                {"display":"none"}, 
                {"display":"none"},
                {"display":"none"})
    
@app.callback(
        Output("dummy-div", "children"),
        Input("btn-set-adaptive", "n_clicks"),
        State("input-blocksize-h", "value"),
        State("input-blocksize-s", "value"),
        State("input-blocksize-v", "value"),
        State("input-constant-h", "value"),
        State("input-constant-s", "value"),
        State("input-constant-v", "value"),
)
def btn_set_adaptive(n_clicks, value_blksz_h, value_blksz_s, value_blksz_v, value_const_h, value_const_s, value_const_v):
    global config_blocksize_h, config_blocksize_s, config_blocksize_v, config_constant_h, config_constant_s, config_constant_v
    if n_clicks>0:
        config_blocksize_h = value_blksz_h if value_blksz_h is not None else config_blocksize_h
        config_blocksize_s = value_blksz_s if value_blksz_s is not None else config_blocksize_s
        config_blocksize_v = value_blksz_v if value_blksz_v is not None else config_blocksize_v
        config_constant_h = value_const_h if value_const_h is not None else config_constant_h
        config_constant_s = value_const_s if value_const_s is not None else config_constant_s
        config_constant_v = value_const_v if value_const_v is not None else config_constant_v
        return ""

@app.callback(
    Output("p-h-filter", "children", allow_duplicate=True),
    Output("p-s-filter", "children", allow_duplicate=True),
    Output("p-v-filter", "children", allow_duplicate=True),
    Output("p-edge", "children", allow_duplicate=True),
    Output("slider-h", "value"),
    Output("slider-s", "value"),
    Output("slider-v", "value"),
    Output("slider-crop-h", "value"),
    Output("slider-crop-w", "value"),
    Output("slider-edge", "value"),
    Output("input-thresh", "value"),
    Output("input-min-line", "value"),
    Output("input-max-gap", "value"),
    Input("btn-load-values", "n_clicks"), prevent_initial_call=True
)

def load_values(n_clicks):
    global path, config_edge, config_h, config_s, config_v, config_thresh_line, config_max_gap, config_min_line, crop_h, crop_w
    if n_clicks > 0:
        try:
            with open(path, "r") as f:
                load_data = json.load(f)
                config_edge = load_data['thresh_edge']
                config_h = load_data['filter_h']
                config_s = load_data['filter_s']
                config_v = load_data['filter_v']
                config_thresh_line = load_data['thresh_line']
                config_max_gap = load_data['max_line_gap']
                config_min_line = load_data['min_line']
                crop_h = load_data['crop_h']
                crop_w = load_data['crop_w']
            return(f"H-Filter: {config_h}", 
                   f"S-Filter: {config_s}", 
                   f"V-Filter: {config_v}", 
                   f"Kantenschwellwert: {config_edge}",
                   config_h,
                   config_s,
                   config_v,
                   crop_h,
                   crop_w,
                   config_edge,
                   config_thresh_line,
                   config_min_line,
                   config_max_gap
                   )
        except:
            return(f"H-Filter: {config_h}", 
                   f"S-Filter: {config_s}", 
                   f"V-Filter: {config_v}", 
                   f"Kantenschwellwert: {config_edge}",
                   config_h,
                   config_s,
                   config_v,
                   crop_h,
                   crop_w,
                   config_edge,
                   config_thresh_line,
                   config_min_line,
                   config_max_gap
                   )

@app.callback(
    Output("status-save", "children"),
    Input("btn-save-values", "n_clicks")   
)
def save_values(n_clicks):
    global path, data, config_edge, config_h, config_v, config_s, config_thresh_line, config_max_gap, config_min_line, crop_h, crop_w
    if n_clicks > 0:
        data['filter_h'] = config_h
        data['filter_s'] = config_s
        data['filter_v'] = config_v
        data['thresh_line'] = config_thresh_line
        data['thresh_edge'] = config_edge
        data['max_line_gap'] = config_max_gap
        data['min_line'] = config_min_line
        data['crop_h'] = crop_h
        data['crop_w'] = crop_w
        data['config_blocksize_h'] = config_blocksize_h
        data['config_blocksize_s'] = config_blocksize_s
        data['config_blocksize_v'] = config_blocksize_v
        data['config_constant_h'] = config_constant_h
        data['config_constant_s'] = config_constant_s
        data['config_constant_v'] = config_constant_v

        with open(path, 'w') as file:
            json.dump(data, file, indent=4)
        return "Einstellungen in config.json gespeichert"


@app.callback(
    Output("status-thresh", "children"),
    Input("btn-line-thresh", "n_clicks"),
    State("input-thresh", "value"),
    State("input-min-line", "value"),
    State("input-max-gap", "value")
)
def read_line_settings(n_clicks, value_thresh, value_min_line, value_max_gap):
    global config_thresh_line, config_min_line, config_max_gap
    if n_clicks > 0:
        if value_thresh is not None:
            config_thresh_line = value_thresh
        if value_min_line is not None:
            config_min_line = value_min_line
        if value_max_gap is not None:
            config_max_gap = value_max_gap
        return "Linieneinstellung übernommen."
    return ""


@app.callback(
    Output("p-h-filter", "children"),
    Output("p-s-filter", "children"),
    Output("p-v-filter", "children"),
    Output("p-edge", "children"),
    Input("slider-h", "value"),
    Input("slider-s", "value"),
    Input("slider-v", "value"),
    Input("slider-crop-h", "value"),
    Input("slider-crop-w", "value"),
    Input("slider-edge", "value"), prevent_initial_call=True
)
def update_p(value_h, value_s, value_v, value_crop_h, value_crop_w, value_edge):
    global config_h, config_s, config_v, crop_h, crop_w, config_edge

    if value_crop_h is not None:
        crop_h = [1 - value_crop_h[1], 1 - value_crop_h[0]]

    if value_crop_w is not None:
        crop_w = value_crop_w

    if value_h is not None:
        config_h = value_h
    if value_s is not None:
        config_s = value_s
    if value_v is not None:
        config_v = value_v
    if value_edge is not None:
        config_edge = value_edge

    return (f"H-Filter: {config_h}", f"S-Filter: {config_s}", f"V-Filter: {config_v}", f"Kantenschwellwert: {config_edge}")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8053, debug=False)
