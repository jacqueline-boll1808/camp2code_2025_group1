# ============================================================
# src/multi_dash_cvcar.py
# Multi‑Dash Setup:
#   "/"         → dash_app_3  (Drive Page, MANUAL Mode)
#   "/tuning/"  → dash_app_2  (HSV/Canny/Hough Tuning)
#
# Gemeinsame CAR = CVCar
# Vollständige Integration deiner bisherigen Dash‑Apps
# + Snapshot (RAW+PRE) inkl. Metadaten-JSON
# ============================================================

import os
import json
from datetime import datetime

from flask import Flask, Response, jsonify

from dash import Dash, html, dcc, callback_context, no_update
from dash.dependencies import Input, Output, State
import dash

import cv2
import numpy as np

# from src.camcar_3 import CamCar
from src.cvcar import CVCar


# ============================================================
# Gemeinsame CAR-Instanz (für beide Dash-Apps)
# ============================================================

CAR = CVCar(
    stream_url=os.environ.get("CAMCAR_STREAM_URL", "http://192.168.0.44:8080/?action=stream"),
    frame_width=int(os.environ.get("CAMCAR_WIDTH", 320)),
    frame_height=int(os.environ.get("CAMCAR_HEIGHT", 240)),
    rotate_degrees=int(os.environ.get("CAMCAR_ROTATE", 180))
)

# Startwerte:
CAR.set_hsv_range(0, 60, 0, 179, 255, 255)
CAR.set_canny_params(100, 200)
CAR.set_hough_params(20, 20, 10)


# ============================================================
# Gemeinsamer Flask‑Server + alle Stream‑Routen
# ============================================================

server = Flask(__name__)

@server.route("/video_stream")
def video_stream():
    return Response(CAR.generate_rotated_stream(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@server.route("/filtered_stream")
def filtered_stream():
    return Response(CAR.generate_filtered_stream(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@server.route("/preproc_stream")
def preproc_stream():
    return Response(CAR.generate_preproc_stream(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@server.route("/vp_status")
def vp_status():
    return jsonify(CAR.get_status())

@server.route("/current_settings")
def current_settings():
    return jsonify({
        "hsv_lower": [int(x) for x in CAR.hsv_lower],
        "hsv_upper": [int(x) for x in CAR.hsv_upper],
        "canny_low": int(CAR.canny_low),
        "canny_high": int(CAR.canny_high),
        "hough_threshold": int(CAR.hough_threshold),
        "hough_minlength": int(CAR.hough_minlength),
        "hough_maxgap": int(CAR.hough_maxgap)
    })


# ============================================================
# Hilfsfunktionen: Rotation + Snapshot (RAW+PRE) + Metadaten
# ============================================================

def _rotate_if_needed(img, deg):
    """
    Rotiere das Bild gemäß deg (0/90/180/270 oder beliebig).
    """
    if img is None:
        return None
    d = int(deg) % 360
    if d == 0:
        return img
    if d == 90:
        return cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    if d == 180:
        return cv2.rotate(img, cv2.ROTATE_180)
    if d == 270:
        return cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
    # Fallback für Nicht-90°-Vielfache
    (h, w) = img.shape[:2]
    M = cv2.getRotationMatrix2D((w // 2, h // 2), d, 1.0)
    return cv2.warpAffine(img, M, (w, h))


def _get_pre_frame():
    """
    Liefert das PRE-Bild (ohne Overlay) für die Snapshot-Ablage.
    Bevorzugt CAR.latest_filtered_frame (empfohlen, auf proc_pre gesetzt),
    fällt andernfalls auf CAR.proc_pre zurück (dein Preproc-BGR).
    """
    # Empfohlen: CVCar setzt self.latest_filtered_frame = self.proc_pre
    pre = getattr(CAR, "latest_filtered_frame", None)
    if pre is not None:
        return pre

    # Fallback: direkt auf proc_pre zugreifen, falls vorhanden
    return getattr(CAR, "proc_pre", None)


def _save_raw_and_pre_pair(cls_value):
    """
    Speichert RAW + PRE (proc_pre; via CAR.latest_filtered_frame oder Fallback) unter ./img/<class>/
    mit Suffixen _raw / _pre. Zusätzlich wird eine JSON-Datei mit Metadaten geschrieben (<base>.json).
    Rotation gemäß CAR.rotate_degrees. Gibt (status_text, saved_count) zurück.
    """
    # ---- Frames holen
    raw = getattr(CAR, "latest_frame", None)
    pre = _get_pre_frame()

    if raw is None and pre is None:
        return "Kein Frame verfügbar – bitte kurz warten und erneut versuchen.", 0

    # ---- Pfade vorbereiten
    deg = int(getattr(CAR, "rotate_degrees", 0))
    out_dir = os.path.join(".", "img", str(cls_value))
    os.makedirs(out_dir, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    base = os.path.join(out_dir, ts)

    # ---- Bilder speichern
    saved = 0
    p_raw = None
    p_pre = None

    try:
        if raw is not None:
            raw_img = _rotate_if_needed(raw.copy(), deg)
            p_raw = f"{base}_raw.jpg"
            if cv2.imwrite(p_raw, raw_img):
                saved += 1
            else:
                p_raw = None  # Schreibfehler

        if pre is not None:
            pre_img = _rotate_if_needed(pre.copy(), deg + 180)
            # Optional: PNG für PRE (verlustfrei) → p_pre = f"{base}_pre.png"
            p_pre = f"{base}_pre.jpg"
            if cv2.imwrite(p_pre, pre_img):
                saved += 1
            else:
                p_pre = None  # Schreibfehler

    except Exception as e:
        return f"Snapshot fehlgeschlagen: {e}", 0

    if saved == 0:
        return "Speichern fehlgeschlagen (RAW/PRE).", 0

    # ---- Metadaten-JSON schreiben
    meta = {
        "timestamp": ts,                         # Zeitstempel (lokal)
        "class": int(cls_value),                 # gelabelte Klasse
        "paths": {
            "raw": p_raw,
            "pre": p_pre
        },
        "image": {
            "frame_width": int(getattr(CAR, "frame_width", 0)),
            "frame_height": int(getattr(CAR, "frame_height", 0)),
            "rotate_degrees": deg
        },
        "params": {
            "hsv_lower": [int(x) for x in getattr(CAR, "hsv_lower", [0, 0, 0])],
            "hsv_upper": [int(x) for x in getattr(CAR, "hsv_upper", [0, 0, 0])],
            "canny_low": int(getattr(CAR, "canny_low", 0)),
            "canny_high": int(getattr(CAR, "canny_high", 0)),
            "hough_threshold": int(getattr(CAR, "hough_threshold", 0)),
            "hough_minlength": int(getattr(CAR, "hough_minlength", 0)),
            "hough_maxgap": int(getattr(CAR, "hough_maxgap", 0))
        }
        # Optional: weitere Felder (Drive-State etc.)
        # "drive": {
        #     "manual_angle": int(getattr(CAR, "manual_angle", 0)),
        #     "manual_speed": int(getattr(CAR, "manual_speed", 0)),
        #     "manual_override": bool(getattr(CAR, "manual_override", False))
        # }
    }

    meta_path = f"{base}.json"
    try:
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
    except Exception as e:
        # Bilder sind gespeichert; JSON scheiterte
        if saved == 2:
            return f"RAW+PRE gespeichert, JSON fehlgeschlagen: {e}", saved
        if p_raw and not p_pre:
            return f"RAW gespeichert, JSON fehlgeschlagen: {e}", saved
        if p_pre and not p_raw:
            return f"PRE gespeichert, JSON fehlgeschlagen: {e}", saved

    # ---- Statusnachricht
    if saved == 2:
        return f"Snapshot-Paar gespeichert (RAW+PRE) + Metadaten: {os.path.basename(meta_path)}", saved
    if p_raw and not p_pre:
        return f"Snapshot gespeichert (nur RAW) + Metadaten: {os.path.basename(meta_path)}", saved
    if p_pre and not p_raw:
        return f"Snapshot gespeichert (nur PRE) + Metadaten: {os.path.basename(meta_path)}", saved

    return "Snapshot abgeschlossen.", saved


# ============================================================
#     DASH_APP_3  (Startseite "/")
# ============================================================

app3 = Dash(
    name="dash_app_3",
    server=server,
    url_base_pathname="/",
    assets_url_path="/app3-assets",
    suppress_callback_exceptions=True
)

# ---- Layout exakt wie deine dash_app_3.py ----

app3.layout = html.Div([
    html.Div([
        dcc.Location(id="app3-url"),
        html.Button("↔ Tuning öffnen", id="app3-btn-goto-tuning", n_clicks=0, style={"marginRight":"8px"}),
        html.Button("↺ Drive", id="app3-btn-goto-drive", n_clicks=0, disabled=True),
    ], style={"marginBottom":"10px"}),

    html.H2('Dash Control – Manuelle Steuerung (Slider) – v3'),

    # --- Manual Controls ---
    html.Div([
        html.H3('Manuelle Fahrzeug-Steuerung'),

        html.Label('Steering Angle (45 = links, 90 = gerade, 135 = rechts)'),
        html.Div(
            dcc.Slider(
                id='manual-steering',
                min=45, max=135, step=1, value=90,
                marks={45:'45', 90:'90', 135:'135'},
                updatemode='drag'
            ),
            style={"width": "300px"}
        ),
        html.Br(),

        html.Label('Speed (-100 rückwärts, +100 vorwärts)'),
        html.Div(
            dcc.Slider(
                id='manual-speed',
                min=-100, max=100, step=1, value=0,
                marks={-100:'-100', 0:'0', 100:'100'},
                updatemode='drag'
            ),
            style={"width": "300px"}
        ),

        html.Label('Fahrtrichtung'),
        dcc.Dropdown(id='manual-direction', options=[
            {'label':'Vorwärts','value':'forward'},
            {'label':'Rückwärts','value':'reverse'}
        ], value='forward', clearable=False, style={'width':'200px'}),
        html.Br(),

        html.Button('Drive', id='btn-manual-drive', n_clicks=0,
                    style={'backgroundColor':'#0a0','color':'white','marginRight':'10px'}),

        html.Button('Stop', id='btn-manual-stop', n_clicks=0,
                    style={'backgroundColor':'#a00','color':'white'}),

        html.Div(id='manual-drive-status', style={'marginTop':'10px','fontWeight':'bold'})
    ], style={'padding':'12px','border':'1px solid #444','marginBottom':'20px'}),

    # --- Bildbereich ---
    html.Div([
        html.Div([
            html.H3("Edges + Overlay"),
            html.Img(
                id="filtered-img",
                src="/filtered_stream",
                style={
                    "width": "320px",
                    "height": "240px",
                    "border": "2px solid #0ff",
                    "marginRight": "20px"
                }
            )
        ], style={"display": "inline-block"}),

        html.Div([
            html.H3("Original"),
            html.Img(
                id="right-img",
                src="/video_stream",
                style={
                    "width": "320px",
                    "height": "240px",
                    "border": "2px solid #888"
                }
            )
        ], style={"display": "inline-block"})
    ]),

    # --- Snapshot Controls (RAW+PRE) ---
    html.Div([
        html.H3("Snapshot (RAW+PRE) speichern"),

        html.Div([
            html.Label("Klasse wählen : "),
            dcc.Dropdown(
                id="snapshot-class",
                options=[{"label": str(v), "value": v} for v in [-2, -1, 0, 1, 2]],
                value=0,
                clearable=False,
                style={"width": "120px", "display": "inline-block", "marginRight": "10px"}
            ),
            html.Button(
                "Snapshot speichern (RAW+PRE)",
                id="btn-snapshot-both",
                n_clicks=0,
                style={"backgroundColor": "#0366d6", "color": "white"}
            ),
        ], style={"marginBottom": "8px"}),

        html.Div(id="snapshot-status", style={"fontWeight": "bold", "marginTop": "4px"})
    ], style={"marginTop": "16px", "padding": "12px", "border": "1px solid #444"})
])


# ---- Callbacks für Drive‑Seite ----

@app3.callback(
    Output('manual-steering','value'),
    Input('manual-steering','value'),
    State('manual-speed','value'),
    State('manual-direction','value')
)
def cb_angle(val, speed, direction):
    CAR.manual_angle = int(val)

    # Nur wenn Drive-Mode aktiv ist → fahren
    if getattr(CAR, 'manual_override', False):
        spd = -abs(speed) if direction == 'reverse' else abs(speed)
        try:
            CAR.drive(angle=int(CAR.manual_angle), speed=int(spd))
        except Exception:
            pass
    return val


@app3.callback(
    Output('manual-speed','value'),
    Input('manual-speed','value'),
    State('manual-steering','value'),
    State('manual-direction','value')
)
def cb_speed(val, steering, direction):
    CAR.manual_speed = int(val)

    # Nur wenn Drive-Mode aktiv ist → fahren
    if getattr(CAR, 'manual_override', False):
        spd = -abs(val) if direction == 'reverse' else abs(val)
        try:
            CAR.drive(angle=int(steering), speed=int(spd))
        except Exception:
            pass
    return val


@app3.callback(
    Output('manual-direction','value'),
    Input('manual-direction','value'),
    State('manual-steering','value'),
    State('manual-speed','value')
)
def cb_dir(val, steering, speed):
    # Speed-Vorzeichen vom Dropdown ableiten
    CAR.manual_speed = -abs(speed) if val == 'reverse' else abs(speed)

    # Nur wenn Drive-Mode aktiv ist → fahren
    if getattr(CAR, 'manual_override', False):
        try:
            CAR.drive(angle=int(steering), speed=int(CAR.manual_speed))
        except Exception:
            pass
    return val


@app3.callback(
    Output('manual-drive-status','children'),
    Input('btn-manual-drive','n_clicks'),
    Input('btn-manual-stop','n_clicks'),
    State('manual-steering','value'),
    State('manual-speed','value'),
    State('manual-direction','value')
)
def cb_drive(n_drive, n_stop, steering, speed, direction):
    ctx = callback_context
    if not ctx.triggered:
        return ''
    btn = ctx.triggered[0]['prop_id'].split('.')[0]

    if btn == 'btn-manual-stop':
        CAR.manual_override = False
        CAR.drive(angle=None, speed=0)
        return 'STOP → Autosteering aktiv.'

    if btn == 'btn-manual-drive':
        CAR.manual_override = True
        spd = -abs(speed) if direction == 'reverse' else abs(speed)
        CAR.manual_angle = int(steering)
        CAR.manual_speed = int(spd)
        CAR.drive(angle=CAR.manual_angle, speed=CAR.manual_speed)
        return f'Manuell aktiv → angle={CAR.manual_angle}, speed={CAR.manual_speed}'

    return ""


@app3.callback(
    Output("snapshot-status", "children"),
    Input("btn-snapshot-both", "n_clicks"),
    State("snapshot-class", "value"),
    prevent_initial_call=True
)
def save_snapshot_raw_pre(n_clicks, cls_value):
    try:
        msg, _ = _save_raw_and_pre_pair(cls_value)
        return msg
    except Exception as e:
        return f"Snapshot (RAW+PRE) fehlgeschlagen: {e}"


@app3.callback(
    Output("app3-url", "pathname"),
    Input("app3-btn-goto-tuning", "n_clicks"),
    Input("app3-btn-goto-drive", "n_clicks"),
    prevent_initial_call=True
)
def app3_nav(to_tuning, to_drive):
    ctx = callback_context
    if not ctx.triggered:
        raise dash.exceptions.PreventUpdate
    btn = ctx.triggered[0]["prop_id"].split(".")[0]
    return "/tuning/" if btn == "app3-btn-goto-tuning" else "/"


# ============================================================
#     DASH_APP_2  (Tuning "/tuning/")
# ============================================================

app2 = Dash(
    name="dash_app_2",
    server=server,
    url_base_pathname="/tuning/",
    assets_url_path="/tuning-assets",
    suppress_callback_exceptions=True
)

# ---- Layout (1:1 wie deine dash_app_2) ----

app2.layout = html.Div([
    html.Div([
        dcc.Location(id="app2-url"),
        html.Button("↔ Drive öffnen", id="app2-btn-goto-drive", n_clicks=0, style={"marginRight":"8px"}),
        html.Button("↺ Tuning", id="app2-btn-goto-tuning", n_clicks=0, disabled=True),
    ], style={"marginBottom":"10px"}),

    html.H2("Gefiltertes Video + Vorverarbeitung + HSV/Canny/Hough Slider + Settings"),

    # SLIDER-BEREICH
    html.Div([

        # ---------------- HSV ----------------
        html.Div([
            html.H3("HSV-Range"),

            html.Label("H_min"),
            dcc.Slider(id="h-min", min=0, max=179, step=1, value=0,
                       marks={i: str(i) for i in range(0, 180, 30)},),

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
            dcc.Slider(id="v-max", min=0, max=255, step=1, value=255,
                       marks={i: str(i) for i in range(0, 260, 30)}),

            html.Div(id="hsv-dummy", style={"display": "none"})

        ], style={
            "width": "350px",
            "display": "inline-block",
            "marginRight": "40px"
        }),

        # ---------------- CANNY ----------------
        html.Div([
            html.H3("Canny Thresholds"),

            html.Label("Canny Low"),
            dcc.Slider(id="canny-low", min=0, max=200, step=1, value=100,
                       marks={0:"0",100:"100",200:"200"}),

            html.Br(),

            html.Label("Canny High"),
            dcc.Slider(id="canny-high", min=0, max=300, step=1, value=200,
                       marks={0:"0",150:"150",300:"300"}),

            html.Div(id="canny-dummy", style={"display":"none"})

        ], style={
            "width": "350px",
            "display": "inline-block",
            "marginRight": "40px"
        }),

        # ---------------- HOUGH ----------------
        html.Div([
            html.H3("HoughLinesP"),

            html.Label("threshold"),
            dcc.Slider(id="hough-threshold", min=1, max=100, step=1, value=20,
                       marks={i:str(i) for i in range(0,110,20)}),

            html.Label("minLineLength"),
            dcc.Slider(id="hough-minlength", min=10, max=200, step=1, value=30,
                       marks={i:str(i) for i in range(10,210,40)}),

            html.Label("maxLineGap"),
            dcc.Slider(id="hough-maxgap", min=1, max=50, step=1, value=10,
                       marks={i:str(i) for i in range(0,60,10)}),

            html.Div(id="hough-dummy", style={"display":"none"})

        ], style={
            "width": "350px",
            "display": "inline-block"
        }),

        # ---------------- SAVE / LOAD ----------------
        html.Div([
            html.H3("Settings speichern / laden"),

            dcc.Input(
                id="settings-name",
                type="text",
                placeholder="settings_name",
                style={"width":"400px"}
            ),

            html.Button("Save Settings", id="btn-save", n_clicks=0,
                        style={"marginLeft":"10px"}),

            html.Button("Load Settings", id="btn-load", n_clicks=0,
                        style={"marginLeft":"10px"}),

            html.Div(id="settings-status",
                     style={"marginTop":"12px","fontWeight":"bold"})
        ], style={
            "width": "350px",
            "display": "inline-block"
        })

    ], style={"marginBottom": "40px"}),

    # BILDER
    html.Div([

        html.Div([
            html.H3("Gefiltert (Edges + Overlay)"),
            html.Img(id="filtered-img",
                     src="/filtered_stream",
                     style={"width":"320px","height":"240px","border":"2px solid #0ff"})
        ], style={"display":"inline-block","marginRight":"20px"}),

        html.Div([
            html.H3("Rechtes Bild"),
            dcc.Dropdown(
                id="right-image-select",
                options=[
                    {"label":"Original (real)", "value":"original"},
                    {"label":"Vorverarbeitet (preproc)","value":"preproc"}
                ],
                value="original",
                clearable=False,
                style={"width":"280px","marginBottom":"8px"}
            ),
            html.Img(id="right-img",
                     src="/video_stream",
                     style={"width":"320px","height":"240px","border":"2px solid #888"})
        ], style={"display":"inline-block"})
    ])
])


# ============================================================
#   app2 – Slider‑Callbacks
# ============================================================

@app2.callback(Output("hsv-dummy","children"),
               Input("h-min","value"),
               Input("s-min","value"),
               Input("v-min","value"),
               Input("h-max","value"),
               Input("s-max","value"),
               Input("v-max","value"))
def update_hsv(hmin, smin, vmin, hmax, smax, vmax):
    CAR.set_hsv_range(hmin, smin, vmin, hmax, smax, vmax)
    return ""

@app2.callback(Output("canny-dummy","children"),
               Input("canny-low","value"),
               Input("canny-high","value"))
def update_canny(cl, ch):
    CAR.set_canny_params(cl, ch)
    return ""

@app2.callback(Output("hough-dummy","children"),
               Input("hough-threshold","value"),
               Input("hough-minlength","value"),
               Input("hough-maxgap","value"))
def update_hough(thr, ml, mg):
    CAR.set_hough_params(thr, ml, mg)
    return ""


@app2.callback(Output("right-img","src"),
               Input("right-image-select","value"))
def update_right_img(v):
    if v == "preproc":
        return "/preproc_stream"
    return "/video_stream"


# ============================================================
# SAVE / LOAD + AUTO‑UPDATE DER SLIDER
# ============================================================

@app2.callback(
    Output("settings-status","children"),

    Output("h-min","value"),
    Output("s-min","value"),
    Output("v-min","value"),
    Output("h-max","value"),
    Output("s-max","value"),
    Output("v-max","value"),
    Output("canny-low","value"),
    Output("canny-high","value"),
    Output("hough-threshold","value"),
    Output("hough-minlength","value"),
    Output("hough-maxgap","value"),

    Input("btn-save","n_clicks"),
    Input("btn-load","n_clicks"),

    State("settings-name","value")
)
def save_load_settings(n_save, n_load, name):
    ctx = callback_context
    if not ctx.triggered:
        raise dash.exceptions.PreventUpdate

    def status_only(msg):
        return (msg,) + (no_update,)*11

    button_id = ctx.triggered[0]["prop_id"].split(".")[0]

    if not name or name.strip()=="":
        return status_only("Bitte einen Dateinamen eingeben!")

    filepath = f"settings/{name}.json"

    # SAVE
    if button_id=="btn-save":
        os.makedirs("settings", exist_ok=True)
        data = {
            "hsv_lower": CAR.hsv_lower.tolist(),
            "hsv_upper": CAR.hsv_upper.tolist(),
            "canny_low": CAR.canny_low,
            "canny_high": CAR.canny_high,
            "hough_threshold": CAR.hough_threshold,
            "hough_minlength": CAR.hough_minlength,
            "hough_maxgap": CAR.hough_maxgap
        }
        with open(filepath,"w") as f:
            json.dump(data,f,indent=2)
        return status_only(f"Settings gespeichert: {filepath}")

    # LOAD
    if button_id=="btn-load":
        if not os.path.exists(filepath):
            return status_only(f"Datei nicht gefunden: {filepath}")

        with open(filepath,"r") as f:
            data = json.load(f)

        CAR.set_hsv_range(*data["hsv_lower"], *data["hsv_upper"])
        CAR.set_canny_params(data["canny_low"], data["canny_high"])
        CAR.set_hough_params(
            data["hough_threshold"],
            data["hough_minlength"],
            data["hough_maxgap"]
        )

        # Auto‑Update der Slider:
        return (
            f"Settings geladen: {filepath}",
            data["hsv_lower"][0],
            data["hsv_lower"][1],
            data["hsv_lower"][2],
            data["hsv_upper"][0],
            data["hsv_upper"][1],
            data["hsv_upper"][2],
            data["canny_low"],
            data["canny_high"],
            data["hough_threshold"],
            data["hough_minlength"],
            data["hough_maxgap"]
        )

    return status_only("")


@app2.callback(
    Output("app2-url", "pathname"),
    Input("app2-btn-goto-drive", "n_clicks"),
    Input("app2-btn-goto-tuning", "n_clicks"),
    prevent_initial_call=True
)
def app2_nav(to_drive, to_tuning):
    ctx = callback_context
    if not ctx.triggered:
        raise dash.exceptions.PreventUpdate
    btn = ctx.triggered[0]["prop_id"].split(".")[0]
    return "/" if btn == "app2-btn-goto-drive" else "/tuning/"


# ============================================================
# Start
# ============================================================

def start_all():
    server.run(host="0.0.0.0", port=8050, debug=False, use_reloader=False)

if __name__ == "__main__":
    start_all()