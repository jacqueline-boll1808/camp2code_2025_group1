# src/dash_app.py

import dash
from dash import Dash, html, dcc
from dash.dependencies import Input, Output
import cv2
import numpy as np

from src.camcar import CamCar
import logging
logging.getLogger('werkzeug').setLevel(logging.ERROR)

# -------------------------------------------------------
# Das CamCar-Objekt wird hier erzeugt und steht für Dash bereit
# -------------------------------------------------------

car = CamCar("http://192.168.0.44:8080/?action=stream")

FRAME_WIDTH  = car.frame_width
FRAME_HEIGHT = car.frame_height
ROTATE_DEGREES = car.rotate_degrees
STREAM_URL = car.stream_url
MID_X = car.mid_x
MID_Y = car.mid_y

app = Dash(__name__)

app.layout = html.Div([
    html.H2("Live Kamera + Vanishing Point"),

    html.Div(id="vp-method-display",
             style={"marginBottom": "10px", "fontWeight": "bold"}),

    html.Div([
        html.Img(
            id="stream-img",
            src=STREAM_URL,
            style={
                "width": f"{FRAME_WIDTH}px",
                "height": f"{FRAME_HEIGHT}px",
                "border": "1px solid #ccc",
                "transform": f"rotate({ROTATE_DEGREES}deg)",
                "transform-origin": "center center",
                "position": "absolute"
            }
        ),
        html.Canvas(
            id="vp-canvas",
            width=FRAME_WIDTH,
            height=FRAME_HEIGHT,
            style={
                "border": "1px solid #ccc",
                "position": "absolute",
                "left": 0,
                "top": 0
            }
        ),
    ], style={
        "position": "relative",
        "width": f"{FRAME_WIDTH}px",
        "height": f"{FRAME_HEIGHT}px"
    }),

    html.Div(id="steering-angle-display",
             style={"marginBottom": "10px", "fontWeight": "bold"}),

    html.Div([
        dcc.Dropdown(
            id="line-mode",
            options=[
                {"label": "Gefilterte Linien", "value": "detected"},
                {"label": "Extrapolierte Linien", "value": "extrapolated"},
            ],
            value="detected",
            clearable=False,
            style={"width": "200px"}
        ),

        dcc.Dropdown(
            id="vp-method",
            options=[
                {"label": "Mean", "value": "mean"},
                {"label": "Median", "value": "median"},
                {"label": "Algorithm 1", "value": "algorithm_1"},
            ],
            value="median",
            clearable=False,
            style={"width": "200px", "marginLeft": "10px"}
        ),
    ], style={"marginTop": "10px", "display": "flex"}),

    dcc.Interval(id="update-interval", interval=500, n_intervals=0),
    dcc.Store(id="lines-data"),
])


# =======================
#  Methode-Anzeige
# =======================
@app.callback(
    Output("vp-method-display", "children"),
    Input("vp-method", "value")
)
def update_method_display(method):
    return f"Aktuelle VP-Methode: {method}"


# =======================
#  Linien + VP + Winkel berechnen
# =======================
@app.callback(
    Output("lines-data", "data"),
    Input("update-interval", "n_intervals"),
    Input("line-mode", "value"),
    Input("vp-method", "value")
)
def update_lines(n, mode, vp_method):

    frame = car.get_frame()
    if frame is None:
        return {"lines": [], "vp": None, "angle": None}

    lines = car.get_lines()

    # Extrapolierte Linien?
    if mode == "extrapolated":
        extrapolated = []
        for (x1, y1, x2, y2, *_) in lines:
            if x2 != x1:
                m = (y2 - y1) / (x2 - x1)
                c = y1 - m * x1
                y0 = c
                yw = m * FRAME_WIDTH + c
                extrapolated.append([0, int(y0), FRAME_WIDTH, int(yw), "extrapolated"])
            else:
                extrapolated.append([x1, 0, x1, FRAME_HEIGHT, "extrapolated"])
        lines = extrapolated
    else:
        # mark detected lines
        lines = [l[:4] + ["detected"] for l in lines]

    # VP
    vp = car.get_vp(vp_method)

    # Winkel
    angle = car.get_angle()

    # Mittellinien hinzufügen
    lines.append([MID_X, 0, MID_X, FRAME_HEIGHT, "mid"])
    lines.append([0, MID_Y, FRAME_WIDTH, MID_Y, "mid"])

    # JSON
    lines_json = [
        {"x1": l[0], "y1": l[1], "x2": l[2], "y2": l[3], "type": l[4]}
        for l in lines
    ]

    vp_json = {"x": int(vp[0]), "y": int(vp[1])} if vp is not None else None

    return {
        "lines": lines_json,
        "vp": vp_json,
        "angle": angle
    }


# =======================
#  Lenkwinkel anzeigen
# =======================
@app.callback(
    Output("steering-angle-display", "children"),
    Input("lines-data", "data")
)
def update_angle(data):
    if not data or data["angle"] is None:
        return "Lenkwinkel: —"
    return f"Lenkwinkel: {data['angle']:.2f}°"


# =======================
# Canvas Client-Side Rendering
# =======================
app.clientside_callback(
    """
    function(data) {
        const canvas = document.getElementById("vp-canvas");
        const ctx = canvas.getContext("2d");
        ctx.clearRect(0,0,canvas.width,canvas.height);
        if(!data) return;

        data.lines.forEach(line => {
            ctx.beginPath();
            ctx.moveTo(line.x1, line.y1);
            ctx.lineTo(line.x2, line.y2);

            ctx.strokeStyle =
                line.type === "mid" ? "white" :
                line.type === "extrapolated" ? "cyan" :
                "yellow";

            ctx.lineWidth = (line.type === "mid") ? 2 : 1;
            ctx.stroke();
        });

        if (data.vp) {
            ctx.fillStyle = "magenta";
            ctx.beginPath();
            ctx.arc(data.vp.x, data.vp.y, 5, 0, 2*Math.PI);
            ctx.fill();
        }
    }
    """,
    Output("vp-canvas", "children"),
    Input("lines-data", "data")
)


# =======================
# STARTFUNKTION (für run_camcar.py)
# =======================
def start_dash():
    # Kein Debug, kein Reloader → stabil im Thread
    app.run_server(host="0.0.0.0", port=8050, debug=False, use_reloader=False)
