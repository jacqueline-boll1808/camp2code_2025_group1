# src/dash_app_2.py

import os
import json
import time
from pathlib import Path
from flask import Flask, Response, jsonify, send_from_directory, request
from dash import Dash, html, dcc
from dash.dependencies import Input, Output, State
from dash import callback_context, no_update
from dash.exceptions import PreventUpdate

from src.camcar_2 import CamCar


CAR = CamCar(
    stream_url="http://192.168.0.44:8080/?action=stream",
    frame_width=320,
    frame_height=240,
    rotate_degrees=180
)

server = Flask(__name__)
app = Dash(__name__, server=server)

RECORDINGS_DIR = Path("recordings")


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


# -------------- REPLAY IMAGE ROUTE ----------------
@server.route("/replay/<session>/<path:filename>")
def replay_file(session, filename):
    # sehr einfache Sicherheitsprüfung (verhindert Traversal)
    session_safe = os.path.basename(session)
    base = RECORDINGS_DIR / session_safe
    if not base.exists():
        return "Session not found", 404
    # Nur Bilder ausliefern
    if not (filename.lower().endswith(".jpg") or filename.lower().endswith(".jpeg") or filename.lower().endswith(".png")):
        return "Only image files allowed", 400
    return send_from_directory(base, filename, as_attachment=False)


# ---------------------- LAYOUT ----------------------
app.layout = html.Div([

    html.H2("Gefiltertes Video + Vorverarbeitung + HSV/Canny/Hough Slider + Settings + Replay"),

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

    ], style={"marginBottom": "30px"}),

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
    ], style={"marginBottom": "30px"}),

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
    ], style={"marginBottom": "40px"}),

    # ========== REPLAY VIEWER ==========
    html.Hr(),
    html.H2("Replay Viewer"),

    html.Div([
        html.Button("Sessions aktualisieren", id="replay-refresh", n_clicks=0, style={"marginRight": "8px"}),
        dcc.Dropdown(id="replay-session", placeholder="Session wählen …", style={"width": "360px", "display": "inline-block"}),
        html.Span(id="replay-session-info", style={"marginLeft": "12px"})
    ], style={"marginBottom": "12px"}),

    # Stores
    dcc.Store(id="replay-filelist"),      # Liste der Bilddateien in Session
    dcc.Store(id="replay-playing", data=False),

    html.Div([
        html.Button("Play", id="replay-play", n_clicks=0, style={"marginRight": "8px"}),
        html.Button("Pause", id="replay-pause", n_clicks=0),
        dcc.Interval(id="replay-timer", interval=200, n_intervals=0, disabled=True),  # 5 FPS default
    ], style={"marginBottom": "8px"}),

    html.Div([
        html.Label("Frame"),
        dcc.Slider(id="replay-index", min=0, max=0, step=1, value=0,
                   marks={0: "0"}, updatemode="drag", tooltip={"always_visible": False})
    ], style={"width": "600px", "marginBottom": "12px"}),

    html.Div([
        html.Div([
            html.Img(id="replay-image", src="", style={"width": "480px", "height": "360px", "border": "2px solid #aaa"})
        ], style={"display": "inline-block", "marginRight": "20px"}),

        html.Div([
            html.H4("Metadaten (JSON)"),
            html.Pre(id="replay-meta", style={
                "width": "380px", "height": "360px", "overflowY": "auto",
                "backgroundColor": "#111", "color": "#0f0", "padding": "8px", "border": "1px solid #444"
            })
        ], style={"display": "inline-block", "verticalAlign": "top"})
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


# ---------------------- SAVE/LOAD SETTINGS ----------------------
@app.callback(
    Output("settings-status", "children"),
    Input("btn-save", "n_clicks"),
    Input("btn-load", "n_clicks"),
    State("settings-name", "value")
)
def save_load_settings(n_save, n_load, name):

    ctx = callback_context
    if not ctx.triggered:
        return ""

    button_id = ctx.triggered[0]["prop_id"].split(".")[0]

    if not name or name.strip() == "":
        return "Bitte einen Dateinamen eingeben!"

    filepath = f"settings/{name}.json"

    # SAVE
    if button_id == "btn-save":
        os.makedirs("settings", exist_ok=True)
        data = {
            "hsv_lower": CAR.hsv_lower.tolist(),
            "hsv_upper": CAR.hsv_upper.tolist(),
            "canny_low": getattr(CAR, "canny_low", 100),
            "canny_high": getattr(CAR, "canny_high", 200),
            "hough_threshold": getattr(CAR, "hough_threshold", 20),
            "hough_minlength": getattr(CAR, "hough_minlength", 20),
            "hough_maxgap": getattr(CAR, "hough_maxgap", 10)
        }
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)
        return f"Settings gespeichert: {filepath}"

    # LOAD
    if button_id == "btn-load":
        if not os.path.exists(filepath):
            return f"Datei nicht gefunden: {filepath}"

        with open(filepath, "r") as f:
            data = json.load(f)

        def as_int(x, default):
            try:
                return int(x)
            except Exception:
                return default

        # Backend aktualisieren (robust cast)
        hl = data.get("hsv_lower", [0,0,0])
        hu = data.get("hsv_upper", [179,255,255])
        CAR.set_hsv_range(
            as_int(hl[0], 0), as_int(hl[1], 0), as_int(hl[2], 0),
            as_int(hu[0], 179), as_int(hu[1], 255), as_int(hu[2], 255)
        )
        CAR.set_canny_params(
            as_int(data.get("canny_low", 100), 100),
            as_int(data.get("canny_high", 200), 200)
        )
        CAR.set_hough_params(
            as_int(data.get("hough_threshold", 20), 20),
            as_int(data.get("hough_minlength", 20), 20),
            as_int(data.get("hough_maxgap", 10), 10)
        )
        return f"Settings geladen: {filepath}"

    return ""


# ====================== REPLAY VIEWER CALLBACKS ======================

def list_sessions():
    if not RECORDINGS_DIR.exists():
        return []
    # Verzeichnisse sortieren (neueste zuerst)
    sessions = [p.name for p in RECORDINGS_DIR.iterdir() if p.is_dir()]
    sessions.sort(key=lambda n: (RECORDINGS_DIR / n).stat().st_mtime, reverse=True)
    return sessions

def list_frames_for_session(session):
    """Liste der frame_*.jpg für eine Session, sortiert."""
    base = RECORDINGS_DIR / os.path.basename(session)
    if not base.exists():
        return []
    files = [f.name for f in base.iterdir()
             if f.is_file() and f.name.lower().endswith(".jpg")]
    files.sort()  # Name enthält Timestamp -> lexikografisch ok
    return files

@app.callback(
    Output("replay-session", "options"),
    Output("replay-session", "value"),
    Output("replay-session-info", "children"),
    Input("replay-refresh", "n_clicks")
)
def populate_sessions(_):
    sessions = list_sessions()
    opts = [{"label": s, "value": s} for s in sessions]
    info = f"{len(sessions)} Session(s) gefunden."
    value = sessions[0] if sessions else None
    return opts, value, info

@app.callback(
    Output("replay-filelist", "data"),
    Output("replay-index", "max"),
    Output("replay-index", "value"),
    Input("replay-session", "value")
)
def load_session_files(session):
    if not session:
        return None, 0, 0
    frames = list_frames_for_session(session)
    if not frames:
        return [], 0, 0
    return frames, max(0, len(frames) - 1), 0

@app.callback(
    Output("replay-playing", "data"),
    Output("replay-timer", "disabled"),
    Input("replay-play", "n_clicks"),
    Input("replay-pause", "n_clicks"),
    State("replay-playing", "data")
)
def toggle_play(n_play, n_pause, playing):
    ctx = callback_context
    if not ctx.triggered:
        raise PreventUpdate
    btn = ctx.triggered[0]["prop_id"].split(".")[0]
    if btn == "replay-play":
        return True, False
    if btn == "replay-pause":
        return False, True
    return playing, not playing

@app.callback(
    Output("replay-index", "value"),
    Input("replay-timer", "n_intervals"),
    State("replay-playing", "data"),
    State("replay-index", "value"),
    State("replay-filelist", "data"),
)
def step_frame(_n, playing, idx, files):
    if not playing or not files:
        raise PreventUpdate
    nxt = (idx + 1) % len(files)
    return nxt

@app.callback(
    Output("replay-image", "src"),
    Output("replay-meta", "children"),
    Input("replay-index", "value"),
    State("replay-session", "value"),
    State("replay-filelist", "data")
)
def show_frame(idx, session, files):
    if session is None or not files:
        return "", ""
    idx = int(idx or 0)
    idx = max(0, min(idx, len(files)-1))
    jpg_name = files[idx]
    json_name = os.path.splitext(jpg_name)[0] + ".json"

    # Bild-URL für <img>
    img_url = f"/replay/{session}/{jpg_name}"

    # JSON laden (serverseitig)
    meta_path = RECORDINGS_DIR / session / json_name
    meta_txt = "{}"
    if meta_path.exists():
        try:
            meta_txt = json.dumps(json.loads(meta_path.read_text(encoding="utf-8")), indent=2)
        except Exception as e:
            meta_txt = json.dumps({"error": f"JSON parse error: {e}"}, indent=2)

    return img_url, meta_txt


# -------------------- START DASH --------------------
def start_dash():
    app.run_server(host="0.0.0.0", port=8050,
                   debug=False, use_reloader=False)