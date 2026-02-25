# src/dash_app_3.py

import os
import json
from pathlib import Path
from flask import Flask, Response, jsonify
from dash import Dash, html, dcc
from dash.dependencies import Input, Output, State
from dash import callback_context
from dash.exceptions import PreventUpdate

from src.camcar_3 import CamCar

# =====================================================================
# CAR INSTANCE
# =====================================================================
CAR = CamCar(
    stream_url="http://192.168.0.44:8080/?action=stream",
    frame_width=320,
    frame_height=240,
    rotate_degrees=180
)

server = Flask(__name__)
app = Dash(__name__, server=server)

# =====================================================================
# STREAM ROUTES
# =====================================================================
@server.route("/filtered_stream")
def filtered_stream():
    return Response(CAR.generate_filtered_stream(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@server.route("/video_stream")
def video_stream():
    return Response(CAR.generate_rotated_stream(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@server.route("/preproc_stream")
def preproc_stream():
    return Response(CAR.generate_preproc_stream(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@server.route("/vp_status")
def vp_status():
    return jsonify(CAR.get_status())


# =====================================================================
# LAYOUT
# =====================================================================
app.layout = html.Div([

    html.H2("Dash Control Panel – Manual Control + Autosteering"),

    # -----------------------------------------------------------------
    # MANUAL CONTROL
    # -----------------------------------------------------------------
    html.Div([
        html.H3("Manuelle Fahrzeug-Steuerung"),

        # Steering Slider
        html.Label("Steering Angle (45 = links, 90 = gerade, 135 = rechts)"),
        html.Div([
            dcc.Slider(
                id="manual-steering",
                min=45, max=135, step=1, value=90,
                marks={45: "45", 90: "90", 135: "135"},
                tooltip={"always_visible": False},
                updatemode="drag"
            )
        ], style={"marginBottom": "20px"}),

        # Speed Slider
        html.Label("Speed (-100 rückwärts, +100 vorwärts)"),
        html.Div([
            dcc.Slider(
                id="manual-speed",
                min=-100, max=100, step=1, value=0,
                marks={-100: "-100", 0: "0", 100: "100"},
                tooltip={"always_visible": False},
                updatemode="drag"
            )
        ], style={"marginBottom": "20px"}),

        # Direction Dropdown
        html.Label("Fahrtrichtung"),
        dcc.Dropdown(
            id="manual-direction",
            options=[
                {"label": "Vorwärts",  "value": "forward"},
                {"label": "Rückwärts", "value": "reverse"},
            ],
            value="forward",
            clearable=False,
            style={"width": "200px", "marginBottom": "20px"}
        ),

        # Buttons
        html.Button(
            "Drive",
            id="btn-manual-drive",
            n_clicks=0,
            style={"backgroundColor": "#0a0", "color": "white",
                   "marginRight": "10px"}
        ),
        html.Button(
            "Stop",
            id="btn-manual-stop",
            n_clicks=0,
            style={"backgroundColor": "#a00", "color": "white"}
        ),

        html.Div(id="manual-drive-status",
                 style={"marginTop": "12px", "fontWeight": "bold"})

    ], style={
        "padding": "15px",
        "border": "1px solid #444",
        "marginBottom": "30px"
    }),

    # -----------------------------------------------------------------
    # IMAGE AREA
    # -----------------------------------------------------------------
    html.Div([
        html.Div([
            html.H3("Edges + Overlay"),
            html.Img(id="filtered-img", src="/filtered_stream",
                     style={"width": "320px", "height": "240px",
                            "border": "2px solid #0ff",
                            "marginRight": "20px"})
        ], style={"display": "inline-block"}),

        html.Div([
            html.H3("Original"),
            html.Img(id="right-img", src="/video_stream",
                     style={"width": "320px", "height": "240px",
                            "border": "2px solid #888"})
        ], style={"display": "inline-block"})
    ])
])

# =====================================================================
# MANUAL DRIVE LIVE CALLBACKS
# =====================================================================

# 1) Steering updates (LIVE!)
@app.callback(
    Output("manual-steering", "value"),
    Input("manual-steering", "value")
)
def update_manual_steering(val):
    CAR.manual_angle = int(val)
    return val


# 2) Speed updates (LIVE!)
@app.callback(
    Output("manual-speed", "value"),
    Input("manual-speed", "value")
)
def update_manual_speed(val):
    CAR.manual_speed = int(val)
    return val


# 3) Direction updates (LIVE!)
@app.callback(
    Output("manual-direction", "value"),
    Input("manual-direction", "value")
)
def update_manual_direction(val):

    if val == "reverse":
        CAR.manual_speed = -abs(CAR.manual_speed)
    else:
        CAR.manual_speed = abs(CAR.manual_speed)

    return val


# =====================================================================
# DRIVE / STOP BUTTON CALLBACK
# =====================================================================
@app.callback(
    Output("manual-drive-status", "children"),
    Input("btn-manual-drive", "n_clicks"),
    Input("btn-manual-stop", "n_clicks"),
    State("manual-steering", "value"),
    State("manual-speed", "value"),
    State("manual-direction", "value")
)
def manual_drive(n_drive, n_stop, steering, speed, direction):

    ctx = callback_context
    if not ctx.triggered:
        return ""

    btn = ctx.triggered[0]["prop_id"].split(".")[0]

    # --- STOP ---
    if btn == "btn-manual-stop":
        CAR.manual_override = False
        CAR.manual_speed = 0
        CAR.drive(angle=None, speed=0)
        return "STOP → Autosteering aktiv."

    # --- DRIVE ---
    if btn == "btn-manual-drive":
        CAR.manual_override = True

        # Richtung sofort berücksichtigen
        if direction == "reverse":
            speed = -abs(speed)
        else:
            speed = abs(speed)

        CAR.manual_angle = int(steering)
        CAR.manual_speed = int(speed)

        return f"Manuell aktiv → angle={CAR.manual_angle}, speed={CAR.manual_speed}"

    return ""


# =====================================================================
# START SERVER
# =====================================================================
def start_dash():
    app.run_server(host="0.0.0.0", port=8050,
                   debug=False, use_reloader=False)