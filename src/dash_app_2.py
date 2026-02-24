# src/dash_app_2.py

import os
import json
from flask import Flask, Response, jsonify
from dash import Dash, html, dcc
from dash.dependencies import Input, Output, State
from dash import callback_context, no_update

from src.camcar_2 import CamCar


CAR = CamCar(
    stream_url="http://192.168.0.44:8080/?action=stream",
    frame_width=320,
    frame_height=240,
    rotate_degrees=180
)

server = Flask(__name__)
app = Dash(__name__, server=server)


# ------------------ STREAM ROUTES ------------------
@server.route("/video_stream")
def video_stream():
    return Response(
        CAR.generate_rotated_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

@server.route("/filtered_stream")
def filtered_stream():
    return Response(
        CAR.generate_filtered_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

@server.route("/preproc_stream")
def preproc_stream():
    return Response(
        CAR.generate_preproc_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

@server.route("/vp_status")
def vp_status():
    return jsonify(CAR.get_status())


# ---------------------- LAYOUT ----------------------
app.layout = html.Div([

    html.H2("Gefiltertes Video + Vorverarbeitung + HSV/Canny/Hough Slider + Settings"),

    # ========== 3-COLUMN SLIDER AREA ==========
    html.Div([

        # ------------ LEFT: HSV ------------
        html.Div([
            html.H3("HSV-Range (steuert cv2.inRange)"),

            html.Label("H_min"),
            dcc.Slider(id="h-min", min=0, max=179, step=1, value=0,
                       marks={i: str(i) for i in range(0, 180, 30)}),

            html.Label("S_min"),
            dcc.Slider(id="s-min", min=0, max=255, step=1, value=0,
                       marks={i: str(i) for i in range(0, 260, 30)}),

            html.Label("V_min"),
            dcc.Slider(id="v-min", min=0, max=255, step=1, value=0,
                       marks={i: str(i) for i in range(0, 260, 30)}),

            html.Br(),

            html.Label("H_max"),
            dcc.Slider(id="h-max", min=0, max=179, step=1, value=179,
                       marks={i: str(i) for i in range(0, 180, 30)}),

            html.Label("S_max"),
            dcc.Slider(id="s-max", min=0, max=255, step=1, value=255,
                       marks={i: str(i) for i in range(0, 260, 30)}),

            html.Label("V_max"),
            dcc.Slider(id="v-max", min=0, max=255, step=1, value=70,
                       marks={i: str(i) for i in range(0, 260, 30)}),

            html.Div(id="hsv-dummy", style={"display": "none"})
        ], style={
            "width": "350px",
            "display": "inline-block",
            "verticalAlign": "top",
            "marginRight": "40px"
        }),

        # ------------ MIDDLE: CANNY ------------
        html.Div([
            html.H3("Canny Thresholds"),

            html.Label("Canny Low"),
            dcc.Slider(id="canny-low", min=0, max=200, step=1, value=100,
                       marks={0: "0", 100: "100", 200: "200"}),

            html.Br(),

            html.Label("Canny High"),
            dcc.Slider(id="canny-high", min=0, max=300, step=1, value=200,
                       marks={0: "0", 150: "150", 300: "300"}),

            html.Div(id="canny-dummy", style={"display": "none"})
        ], style={
            "width": "350px",
            "display": "inline-block",
            "verticalAlign": "top",
            "marginRight": "40px"
        }),

        # ------------ RIGHT: HOUGH ------------
        html.Div([
            html.H3("HoughLinesP"),

            html.Label("threshold"),
            dcc.Slider(id="hough-threshold", min=1, max=100, step=1, value=20,
                       marks={i: str(i) for i in range(0, 110, 20)}),

            html.Label("minLineLength"),
            dcc.Slider(id="hough-minlength", min=10, max=200, step=1, value=20,
                       marks={i: str(i) for i in range(10, 210, 40)}),

            html.Label("maxLineGap"),
            dcc.Slider(id="hough-maxgap", min=1, max=50, step=1, value=10,
                       marks={i: str(i) for i in range(0, 60, 10)}),

            html.Div(id="hough-dummy", style={"display": "none"})
        ], style={
            "width": "350px",
            "display": "inline-block",
            "verticalAlign": "top"
        }),

    ], style={"marginBottom": "40px"}),

    # ========== SAVE / LOAD SETTINGS ==========
    html.Div([
        html.H3("Settings speichern / laden"),

        dcc.Input(
            id="settings-name",
            type="text",
            placeholder="z.B. settings_dunkel_spiegelnder_boden",
            style={"width": "400px"}
        ),

        html.Button("Save Settings", id="btn-save", n_clicks=0,
                    style={"marginLeft": "10px"}),

        html.Button("Load Settings", id="btn-load", n_clicks=0,
                    style={"marginLeft": "10px"}),

        html.Div(id="settings-status", style={"marginTop": "12px", "fontWeight": "bold"})
    ], style={"marginBottom": "40px"}),

    # ========== IMAGE AREA ==========
    html.Div([

        html.Div([
            html.H3("Gefiltert (Edges + Overlay)"),
            html.Img(
                id="filtered-img", src="/filtered_stream",
                style={"width": "320px", "height": "240px", "border": "2px solid #0ff"}
            )
        ], style={"display": "inline-block", "marginRight": "20px"}),

        html.Div([
            html.H3("Rechtes Bild"),
            dcc.Dropdown(
                id="right-image-select",
                options=[
                    {"label": "Original (real)", "value": "original"},
                    {"label": "Vorverarbeitet (preproc)", "value": "preproc"},
                ],
                value="original", clearable=False,
                style={"width": "280px", "marginBottom": "8px"}
            ),
            html.Img(
                id="right-img", src="/video_stream",
                style={"width": "320px", "height": "240px", "border": "2px solid #888"}
            )
        ], style={"display": "inline-block"})
    ])
])


# ---------------------- HSV Callback ----------------------
@app.callback(
    Output("hsv-dummy", "children"),
    Input("h-min", "value"),
    Input("s-min", "value"),
    Input("v-min", "value"),
    Input("h-max", "value"),
    Input("s-max", "value"),
    Input("v-max", "value"),
)
def update_hsv(hmin, smin, vmin, hmax, smax, vmax):
    CAR.set_hsv_range(hmin, smin, vmin, hmax, smax, vmax)
    return ""


# ---------------------- Canny Callback ----------------------
@app.callback(
    Output("canny-dummy", "children"),
    Input("canny-low", "value"),
    Input("canny-high", "value"),
)
def update_canny(clow, chigh):
    CAR.set_canny_params(clow, chigh)
    return ""


# ---------------------- Hough Callback ----------------------
@app.callback(
    Output("hough-dummy", "children"),
    Input("hough-threshold", "value"),
    Input("hough-minlength", "value"),
    Input("hough-maxgap", "value"),
)
def update_hough(thr, ml, mg):
    CAR.set_hough_params(thr, ml, mg)
    return ""


# ---------------------- Right Image Callback ----------------------
@app.callback(
    Output("right-img", "src"),
    Input("right-image-select", "value")
)
def switch_right_image(mode):
    if mode == "preproc":
        return "/preproc_stream"
    return "/video_stream"


# ---------------------- SAVE / LOAD SETTINGS ----------------------
@app.callback(
    Output("h-min", "value"),
    Output("s-min", "value"),
    Output("v-min", "value"),
    Output("h-max", "value"),
    Output("s-max", "value"),
    Output("v-max", "value"),
    Output("canny-low", "value"),
    Output("canny-high", "value"),
    Output("hough-threshold", "value"),
    Output("hough-minlength", "value"),
    Output("hough-maxgap", "value"),
    Output("settings-status", "children"),
    Input("btn-save", "n_clicks"),
    Input("btn-load", "n_clicks"),
    State("settings-name", "value"),
    State("h-min", "value"), State("s-min", "value"), State("v-min", "value"),
    State("h-max", "value"), State("s-max", "value"), State("v-max", "value"),
    State("canny-low", "value"), State("canny-high", "value"),
    State("hough-threshold", "value"),
    State("hough-minlength", "value"),
    State("hough-maxgap", "value")
)

def save_load_settings(n_save, n_load, name,
                       hmin, smin, vmin, hmax, smax, vmax,
                       clow, chigh, hthr, hml, hmg):

    ctx = callback_context
    if not ctx.triggered:
        # nichts getan → Slider bleiben wie sie sind, Status leer
        return (hmin, smin, vmin, hmax, smax, vmax,
                clow, chigh, hthr, hml, hmg, "")

    button_id = ctx.triggered[0]["prop_id"].split(".")[0]

    # Eingabe prüfen
    if not name or name.strip() == "":
        return (hmin, smin, vmin, hmax, smax, vmax,
                clow, chigh, hthr, hml, hmg,
                "Bitte einen Dateinamen eingeben!")

    filepath = f"settings/{name}.json"

    # --- SAVE ---
    if button_id == "btn-save":
        os.makedirs("settings", exist_ok=True)
        data = {
            "hmin": hmin, "smin": smin, "vmin": vmin,
            "hmax": hmax, "smax": smax, "vmax": vmax,
            "canny_low": clow, "canny_high": chigh,
            "hough_threshold": hthr,
            "hough_minlength": hml,
            "hough_maxgap": hmg
        }
        try:
            with open(filepath, "w") as f:
                json.dump(data, f, indent=2)
            status = f"Settings gespeichert: {filepath}"
        except Exception as e:
            status = f"Fehler beim Speichern: {e}"

        # Slider unverändert zurückgeben (UI bleibt wie es ist)
        return (hmin, smin, vmin, hmax, smax, vmax,
                clow, chigh, hthr, hml, hmg, status)

    # --- LOAD ---
    elif button_id == "btn-load":
        if not os.path.exists(filepath):
            status = f"Datei nicht gefunden: {filepath}"
            # Slider unverändert lassen
            return (hmin, smin, vmin, hmax, smax, vmax,
                    clow, chigh, hthr, hml, hmg, status)

        try:
            with open(filepath, "r") as f:
                data = json.load(f)

            # Backend sofort updaten
            CAR.set_hsv_range(data["hmin"], data["smin"], data["vmin"],
                              data["hmax"], data["smax"], data["vmax"])
            CAR.set_canny_params(data["canny_low"], data["canny_high"])
            CAR.set_hough_params(data["hough_threshold"],
                                 data["hough_minlength"],
                                 data["hough_maxgap"])

            status = f"Settings geladen: {filepath}"

            # Slider-Werte im UI sichtbar updaten (LADEN!)
            return (data["hmin"], data["smin"], data["vmin"],
                    data["hmax"], data["smax"], data["vmax"],
                    data["canny_low"], data["canny_high"],
                    data["hough_threshold"], data["hough_minlength"], data["hough_maxgap"],
                    status)

        except Exception as e:
            status = f"Fehler beim Laden: {e}"
            # Slider unverändert lassen
            return (hmin, smin, vmin, hmax, smax, vmax,
                    clow, chigh, hthr, hml, hmg, status)

    # Fallback
    return (hmin, smin, vmin, hmax, smax, vmax,
            clow, chigh, hthr, hml, hmg, "")


# -------------------- START DASH --------------------
def start_dash():
    app.run_server(host="0.0.0.0", port=8050,
                   debug=False, use_reloader=False)