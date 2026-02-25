from dash import Dash, html, dcc, Input, Output, State
import dash_bootstrap_components as dbc
from flask import Flask, Response
import dash_daq as daq
import cv2
import numpy as np
import json
import os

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
    global lines, config_edge, config_thresh_line, config_min_line, config_max_gap
    while True:
        frame = opencv_car.frame
        if frame is not None:
            resized = cv2.resize(frame, None, fx=0.5, fy=0.5)
            median_blurred = opencv_car.compute_filters(resized, config_h, config_s, config_v, crop_h, crop_w)
            edges, lines = opencv_car.get_lines(median_blurred, config_edge, config_thresh_line, config_min_line, config_max_gap)

            _, frame_as_jpeg = cv2.imencode(".jpeg", edges)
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
    return Response(calibrate_filter(), mimetype='multipart/x-mixed-replace; boundary=frame')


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
    dbc.Input(id="input-thresh", placeholder="20", type="number")
])

min_line_input = html.Div([
    html.P("Bitte eine Zahl für die minimale Linienlänge angeben"),
    dbc.Input(id="input-min-line", placeholder="20", type="number")
])

max_line_gap_input = html.Div([
    html.P("Bitte eine Zahl für die maximale Linienlücke angeben"),
    dbc.Input(id="input-max-gap", placeholder="10", type="number")
])

# app.layout = dbc.Container([
#     navbar,
#     dbc.Row([
#         dbc.Col(
#             children=[
#                 html.Div(
#                     dbc.Checklist(
#                         id="adaptive-switch",
#                         options=[{"label": "", "value": "on"}],
#                         value=[],
#                         switch=True,
#                         inline=True,
#                         style={"margin": "0"}
#                     ),
#                     style={
#                         "width": "60px",
#                         "display": "flex",
#                         "justifyContent": "flex-start",
#                         "alignItems": "center"
#                     }
#                 ),
#             ],
#             width="auto",
#             style={
#                 "display": "flex",
#                 "alignItems": "center",
#                 "padding": "0 6px 3px 0",
#                 "margin": "0"
#             }
#         ),

#         dbc.Col(
#             html.Div(
#                 html.Span(
#                     id="adaptive-label",
#                     children="non-adaptive",
#                     style={
#                         "fontSize": "18px",
#                         "paddingLeft": "5px",
#                         "textAlign": "left"
#                     }
#                 ),
#                 style={
#                     "minWidth": "120px",
#                     "display": "flex",
#                     "alignItems": "center"
#                 }
#             ),
#             width="auto"
#         )
#     ],
#     justify="end",
#     style={"display": "flex", "alignItems": "center", "marginBottom": "10px"}
#     ),

#     dbc.Row([
#         dbc.Col([
#             html.H1("Bildzuschnitt"),
#             html.H4("Bitte Slider für Bildausschnitt einstellen!"),

#             dbc.Row([
#                 dbc.Col(
#                     [
#                         dcc.RangeSlider(
#                             id="slider-crop-h",
#                             min=0, max=1, value=[0, 1],
#                             allowCross=False,
#                             vertical=True,
#                             verticalHeight=300
#                         )
#                     ],
#                     width="auto",
#                     style={"padding": "0", "margin": "0"}
#                 ),

#                 dbc.Col(
#                     [
#                         html.Div(
#                             html.Img(src="/video_stream", style={"maxWidth": "100%"}),
#                             style={"textAlign": "center"}
#                         )
#                     ],
#                     width=True
#                 )
#             ]),

#             html.Br(),
#             dcc.RangeSlider(id="slider-crop-w", min=0, max=1, value=[0, 1], allowCross=False),

#             line_thresh_input,
#             min_line_input,
#             max_line_gap_input,
#             dbc.Button('Linieneinstellung übernehmen', id="btn-line-thresh", n_clicks=0),
#             html.P("", id="status-thresh")
#         ]),

#         dbc.Col([
#             html.H1("Filterkalibrierung"),
#             html.H4("Bitte die Slider auf die gewünschten Werte einstellen!"),
#             html.Div(html.Img(src="/filter_calibrate")),
#             html.P("Bitte gewünschte Block Size eingeben.", id="p-block-size"),
#             dbc.Input(id="input-block-size", placeholder="351", type="number", style={"display":"none"}),
#             html.P("Bitte gewünschte Constant eingeben.", id="p-constant"),
#             dbc.Input(id="input-constant-adaptive", placeholder="2", type="number", style={"display":"none"}),
#             html.P("H-Filter", id="p-h-filter"),
#             dcc.RangeSlider(id="slider-h", min=0, max=180, value=[0, 180], allowCross=False),
#             html.P("S-Filter", id="p-s-filter"),
#             dcc.RangeSlider(id="slider-s", min=0, max=255, value=[0, 255], allowCross=False),
#             html.P("V-Filter", id="p-v-filter"),
#             dcc.RangeSlider(id="slider-v", min=0, max=255, value=[0, 255], allowCross=False),
#             html.P("Kantenschwellwert", id="p-edge"),
#             dcc.RangeSlider(id="slider-edge", min=0, max=255, value=[0, 255], allowCross=False),
#         ])
#     ]),

#     dbc.Row([
#         dbc.Col([
#             html.P("", id="status-save"),
#             dbc.Button('Einstellungen speichern', id="btn-save-values", n_clicks=0)
#         ])
#     ])
# ])
app.layout = dbc.Container(
    [
        navbar,

        # Zeile für Adaptive-Switch (vorerst nur optisch leicht beruhigt)
        dbc.Row(
            [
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
                )
            ],
            justify="end",
            style={
                "display": "flex",
                "alignItems": "center",
                "marginBottom": "10px"
            }
        ),

        # Hauptbereich: Bildzuschnitt + Filterkalibrierung
        dbc.Row(
            [
                # ---------------- Bildzuschnitt ----------------
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader(html.H4("Bildzuschnitt")),
                            dbc.CardBody(
                                [
                                    html.P("Bitte Slider für Bildausschnitt einstellen!"),

                                    dbc.Row(
                                        [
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
                                            )
                                        ]
                                    ),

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
                                ]
                            )
                        ],
                        className="mb-4"
                    ),
                    md=6
                ),

                # ---------------- Filterkalibrierung ----------------
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader(html.H4("Filterkalibrierung")),
                            dbc.CardBody(
                                [
                                    html.P("Bitte die Slider auf die gewünschten Werte einstellen!"),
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

                                    html.P("Bitte gewünschte Block Size eingeben.", id="p-block-size"),
                                    dbc.Input(
                                        id="input-block-size",
                                        placeholder="351",
                                        type="number",
                                        style={"display": "none"}
                                    ),

                                    html.P("Bitte gewünschte Constant eingeben.", id="p-constant"),
                                    dbc.Input(
                                        id="input-constant-adaptive",
                                        placeholder="2",
                                        type="number",
                                        style={"display": "none"}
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

        # Speichern-Button unten
        dbc.Row(
            [
                dbc.Col(
                    [
                        html.P("", id="status-save"),
                        dbc.Button(
                            "Einstellungen speichern",
                            id="btn-save-values",
                            n_clicks=0,
                            color="primary"
                        )
                    ]
                )
            ]
        )
    ],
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
    Output("slider-h", "style"),
    Output("slider-s", "style"),
    Output("slider-v", "style"),
    Output("p-h-filter", "style"),
    Output("p-s-filter", "style"),
    Output("p-v-filter", "style"),
    Output("input-block-size", "style"),
    Output("input-constant-adaptive", "style"),
    Output("p-block-size", "style"),
    Output("p-constant", "style"),
    Input("toggle-adaptive","value")
)
def switch_adaptive(value):
    global state_toggle
    if value:
        state_toggle = True
        return ({"display":"none"}, 
                {"display":"none"}, 
                {"display":"none"}, 
                {"display":"none"}, 
                {"display":"none"}, 
                {"display":"none"}, 
                {"display":"block"}, 
                {"display":"block"}, 
                {"display":"block"}, 
                {"display":"block"})
    else:
        return ({"display":"block"}, 
                {"display":"block"}, 
                {"display":"block"}, 
                {"display":"block"}, 
                {"display":"block"}, 
                {"display":"block"}, 
                {"display":"none"}, 
                {"display":"none"}, 
                {"display":"none"}, 
                {"display":"none"})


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
    Input("slider-edge", "value")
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
