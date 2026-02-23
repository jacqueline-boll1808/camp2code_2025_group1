import dash
from dash import html, dcc
from dash.dependencies import Input, Output
import subprocess
import requests
import cv2
import numpy as np
import base64
import os
import signal
import sys

# ======================================================
# MJPG-Streamer URL (vom Raspberry Pi anpassen!)
# ======================================================
STREAM_URL = "http://192.168.0.44:8080/?action=stream"  # Deine Raspberry-IP hier eintragen
FRAME_WIDTH = 320
FRAME_HEIGHT = 240

# Rotation festlegen (0, 90, 180, 270)
ROTATE_DEGREES = 180

# ======================================================
# Vanishing Point Funktionen
# ======================================================
REJECT_DEGREE_TH = 4.0

def FilterLines(Lines):
    FinalLines = []
    for Line in Lines:
        [[x1, y1, x2, y2]] = Line
        x1, y1, x2, y2 = float(x1), float(y1), float(x2), float(y2)
        if any(np.isnan(v) for v in [x1, y1, x2, y2]):
            continue
        if any(abs(v) > 5000 for v in [x1, y1, x2, y2]):
            continue
        dx, dy = x2 - x1, y2 - y1
        m = dy / dx if abs(dx) > 1e-6 else 1e9
        c = y2 - m * x2
        theta = abs(np.degrees(np.arctan(m)))
        if not (REJECT_DEGREE_TH <= theta <= 90 - REJECT_DEGREE_TH):
            continue
        length = np.sqrt(dx*dx + dy*dy)
        if length > 2000:
            continue
        FinalLines.append([x1, y1, x2, y2, m, c, length])
    if len(FinalLines) > 10:
        FinalLines = sorted(FinalLines, key=lambda x: x[-1], reverse=True)[:10]
    return FinalLines

def GetLines(Image):
    GrayImage = cv2.cvtColor(Image, cv2.COLOR_BGR2GRAY)
    BlurGrayImage = cv2.GaussianBlur(GrayImage, (5, 5), 1)
    EdgeImage = cv2.Canny(BlurGrayImage, 40, 255)
    Lines = cv2.HoughLinesP(EdgeImage, 1, np.pi/180, threshold=50, minLineLength=10, maxLineGap=15)
    if Lines is None:
        return []
    return FilterLines(Lines)

def GetVanishingPoint(Lines):
    if len(Lines) < 2:
        return None
    A, b = [], []
    for L in Lines:
        m, c = L[4], L[5]
        A.append([m, -1])
        b.append(-c)
    A, b = np.array(A), np.array(b)
    try:
        x0, y0 = np.linalg.lstsq(A, b, rcond=None)[0]
        return int(x0), int(y0)
    except:
        return None

# ======================================================
# MJPG-Stream Frame holen
# ======================================================
def get_frame_from_mjpg(url):
    try:
        r = requests.get(url, stream=True, timeout=2)
        bytes_data = b''
        for chunk in r.iter_content(chunk_size=1024):
            bytes_data += chunk
            a, b = bytes_data.find(b'\xff\xd8'), bytes_data.find(b'\xff\xd9')
            if a != -1 and b != -1:
                jpg = bytes_data[a:b+2]
                bytes_data = bytes_data[b+2:]
                img = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                return img
    except:
        return None
    return None

# ======================================================
# Vanishing Point Bild erzeugen mit Dropdown & Farbcode
# ======================================================
def get_vp_frame(mode="filtered"):
    frame = get_frame_from_mjpg(STREAM_URL)
    if frame is None:
        return ""
    frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
    # Rotation
    if ROTATE_DEGREES != 0:
        if ROTATE_DEGREES == 90:
            frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        elif ROTATE_DEGREES == 180:
            frame = cv2.rotate(frame, cv2.ROTATE_180)
        elif ROTATE_DEGREES == 270:
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
    vp_frame = frame.copy()

    # Gefilterte Linien (für VP)
    Lines_filtered = GetLines(vp_frame)
    VP = GetVanishingPoint(Lines_filtered)

    # Linien zeichnen
    Lines_draw, line_color = [], (0, 255, 0)
    if mode == "filtered":
        Lines_draw, line_color = Lines_filtered, (0, 255, 0)  # grün
    else:
        # Alle Hough-Lines
        Gray = cv2.cvtColor(vp_frame, cv2.COLOR_BGR2GRAY)
        Blur = cv2.GaussianBlur(Gray, (5,5), 1)
        Edge = cv2.Canny(Blur, 40, 255)
        HoughLines = cv2.HoughLinesP(Edge, 1, np.pi/180, 50, minLineLength=10, maxLineGap=15)
        Lines_draw, line_color = HoughLines if HoughLines is not None else [], (255, 0, 0)  # blau

    for L in Lines_draw:
        if mode == "filtered":
            x1, y1, x2, y2 = map(int, L[:4])
        else:
            [[x1, y1, x2, y2]] = L
            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
        cv2.line(vp_frame, (x1, y1), (x2, y2), line_color, 2)

    # VP zeichnen
    if VP is not None:
        cv2.circle(vp_frame, (int(VP[0]), int(VP[1])), 6, (0, 0, 255), -1)  # rot

    _, buf = cv2.imencode(".jpg", vp_frame)
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode()

# ======================================================
# MJPG-Streamer Status
# ======================================================
def service_running():
    try:
        status = subprocess.check_output(["systemctl", "is-active", "mjpg-streamer"], text=True).strip()
        return status == "active"
    except:
        return False

# ======================================================
# DASH APP
# ======================================================
app = dash.Dash(__name__)

app.layout = html.Div([
    html.H2("Live Kamera Dashboard (MJPG-Stream + Vanishing Point)"),

    html.Div([
        html.Button("lsof /dev/video0", id="lsof-btn", style={"margin": "5px"}),
        html.Button("stop mjpg-streamer", id="stop-btn", style={"margin": "5px"}),
        html.Button("start mjpg-streamer", id="start-btn", style={"margin": "5px"}),
        html.Button("EXIT", id="exit-btn", style={"backgroundColor": "red", "color": "white", "margin": "5px"})
    ]),
    html.Div(id="command-output", style={"whiteSpace": "pre", "marginTop": "10px"}),

    html.Div([
        html.Div([
            html.H3("MJPG-Stream"),
            html.Img(id="stream-img", src="", style={
                "width": "320px", "height": "240px", "border": "1px solid #ccc",
                "transform": f"rotate({ROTATE_DEGREES}deg)",
                "transform-origin": "center center"
            })
        ], style={"marginRight": "20px"}),

        html.Div([
            html.H3("Vanishing Point Analyse"),
            html.Label("Linienmodus:"),
            dcc.Dropdown(
                id="vp-mode-dropdown",
                options=[
                    {"label": "Gefilterte Linien", "value": "filtered"},
                    {"label": "Alle Hough-Lines", "value": "all"}
                ],
                value="filtered",
                clearable=False,
                style={"width": "200px", "marginBottom": "10px"}
            ),
            html.Img(id="vp-img", src="", style={"width": "320px", "height": "240px", "border": "1px solid #ccc"})
        ])
    ], style={"display": "flex", "marginTop": "20px"}),

    dcc.Interval(id="update-interval", interval=500, n_intervals=0)
])

# ======================================================
# CALLBACKS
# ======================================================
@app.callback(
    Output("command-output", "children"),
    Output("stream-img", "src"),
    Input("lsof-btn", "n_clicks"),
    Input("stop-btn", "n_clicks"),
    Input("start-btn", "n_clicks"),
    Input("exit-btn", "n_clicks"),
    Input("update-interval", "n_intervals")
)
def control(lsof, stop, start, exit, n):
    ctx = dash.callback_context
    stream_src = STREAM_URL if service_running() else ""
    if ctx.triggered:
        btn = ctx.triggered[0]["prop_id"].split(".")[0]
        if btn == "lsof-btn":
            try:
                out = subprocess.check_output(["lsof", "/dev/video0"], text=True)
                return out if out.strip() else "Keine Prozesse blockieren /dev/video0", stream_src
            except:
                return "Keine Prozesse blockieren /dev/video0", stream_src
        if btn == "stop-btn":
            subprocess.run(["sudo", "systemctl", "stop", "mjpg-streamer"])
            return "mjpg-streamer gestoppt.", ""
        if btn == "start-btn":
            subprocess.run(["sudo", "systemctl", "start", "mjpg-streamer"])
            return "mjpg-streamer gestartet.", STREAM_URL
        if btn == "exit-btn":
            os.kill(os.getpid(), signal.SIGINT)
    return "Bereit.", stream_src

@app.callback(
    Output("vp-img", "src"),
    Input("update-interval", "n_intervals"),
    Input("vp-mode-dropdown", "value")
)
def update_vp(n, mode):
    return get_vp_frame(mode)

# ======================================================
# START SERVER
# ======================================================
if __name__ == "__main__":
    try:
        app.run_server(host="0.0.0.0", port=8050)
    except KeyboardInterrupt:
        print("Dash-App beendet.")
