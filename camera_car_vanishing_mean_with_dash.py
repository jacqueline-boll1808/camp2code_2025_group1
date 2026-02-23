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
STREAM_URL = "http://192.168.0.44:8080/?action=stream"
FRAME_WIDTH = 320
FRAME_HEIGHT = 240
ROTATE_DEGREES = 180

# ======================================================
# Vanishing Point Einstellungen
# ======================================================
REJECT_DEGREE_TH = 4.0

# ======================================================
# Helper: MJPG-Stream Frame
# ======================================================
def get_frame_from_mjpg(url):
    try:
        r = requests.get(url, stream=True, timeout=2)
        bytes_data = b''
        for chunk in r.iter_content(chunk_size=1024):
            bytes_data += chunk
            a = bytes_data.find(b'\xff\xd8')
            b = bytes_data.find(b'\xff\xd9')
            if a != -1 and b != -1:
                jpg = bytes_data[a:b+2]
                bytes_data = bytes_data[b+2:]
                img = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                return img
    except:
        return None
    return None

# ======================================================
# Linien Filterfunktion
# ======================================================
def FilterLines(Lines):
    FinalLines = []
    for Line in Lines:
        [[x1, y1, x2, y2]] = Line
        x1, y1, x2, y2 = float(x1), float(y1), float(x2), float(y2)
        if any(np.isnan(v) for v in [x1, y1, x2, y2]):
            continue
        dx = x2 - x1
        dy = y2 - y1
        if abs(dx) < 1e-6:
            m = 1e9
        else:
            m = dy / dx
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

def GetHoughLinesFromP(lines, img_shape=(FRAME_HEIGHT, FRAME_WIDTH)):
    """
    Extrapoliert kurze HoughLinesP-Segmente über das gesamte Bild.
    Input:
        lines: Liste von [x1, y1, x2, y2, ...] aus GetHoughLinesP
        img_shape: (Höhe, Breite) des Bildes
    Rückgabe:
        Liste von [x1, y1, x2, y2], jede Linie extrapoliert
    """
    h, w = img_shape
    extrapolated = []
    for line in lines:
        x1, y1, x2, y2 = line[:4]
        if x2 - x1 != 0:
            m = (y2 - y1) / (x2 - x1)
            c = y1 - m * x1
            # Schnittpunkte mit Bildgrenzen berechnen
            y0 = c
            yw = m * w + c
            x0 = -c / m if m != 0 else x1
            xh = (h - c) / m if m != 0 else x2
            # Grenze auf Bildgröße clippen
            pts = [
                (0, int(np.clip(y0, 0, h))),
                (w, int(np.clip(yw, 0, h))),
                (int(np.clip(x0, 0, w)), 0),
                (int(np.clip(xh, 0, w)), h)
            ]
            # Zwei Punkte auswählen, die innerhalb des Bildes liegen
            valid_pts = [p for p in pts if 0 <= p[0] <= w and 0 <= p[1] <= h]
            if len(valid_pts) >= 2:
                extrapolated.append([valid_pts[0][0], valid_pts[0][1], valid_pts[1][0], valid_pts[1][1]])
        else:
            # Vertikale Linie
            extrapolated.append([x1, 0, x2, h])
    return extrapolated


def GetHoughLinesP(Image):
    gray = cv2.cvtColor(Image, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 1)
    edges = cv2.Canny(blur, 40, 255)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=50, minLineLength=10, maxLineGap=15)
    return FilterLines(lines) if lines is not None else []


# ======================================================
# Hough-Lines über gesamtes Bild verlängert
# ======================================================
# Alte Funktion: GetExtrapolatedHoughLines
# Neue Funktion:
def GetHoughLines(Image):
    gray = cv2.cvtColor(Image, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 1)
    edges = cv2.Canny(blur, 40, 255)
    lines = cv2.HoughLines(edges, 1, np.pi/180, 100)

    h, w = Image.shape[:2]
    segments = []

    if lines is not None:
        for line in lines:
            rho, theta = line[0]
            a = np.cos(theta)
            b = np.sin(theta)

            points = []

            # Schnittpunkte mit allen vier Kanten berechnen
            if b != 0:
                y = int((rho - 0 * a) / b)
                if 0 <= y <= h:
                    points.append((0, y))
                y = int((rho - w * a) / b)
                if 0 <= y <= h:
                    points.append((w, y))
            if a != 0:
                x = int((rho - 0 * b) / a)
                if 0 <= x <= w:
                    points.append((x, 0))
                x = int((rho - h * b) / a)
                if 0 <= x <= w:
                    points.append((x, h))

            # Nur Linien mit mindestens 2 sichtbaren Schnittpunkten nehmen
            if len(points) >= 2:
                segments.append([points[0][0], points[0][1], points[1][0], points[1][1]])

    return segments



# ======================================================
# Vanishing Point Berechnung
# ======================================================
def perp(a):
    b = np.empty_like(a)
    b[0] = -a[1]
    b[1] = a[0]
    return b

def seg_intersect(s1, s2):
    da = s1[0] - s1[1]
    db = s2[0] - s2[1]
    dp = s1[0] - s2[0]
    dap = perp(da)
    denom = np.dot(dap, db)
    if denom == 0:
        return np.array([np.nan, np.nan])
    num = np.dot(dap, dp)
    return (num / denom.astype(float)) * db + s2[0]

def GetVanishingPointFromSegments(segments):
    intersections = []
    for i, s1 in enumerate(segments):
        for j, s2 in enumerate(segments[i:], start=i):
            if i != j:
                pt = seg_intersect(s1, s2)
                if not np.isnan(pt).any():
                    intersections.append(pt)
    if len(intersections) == 0:
        return None
    vp = np.mean(intersections, axis=0).astype(int)
    return vp

# ======================================================
# Vanishing Point Bild mit Rotation + Dropdown
# ======================================================
def get_vp_frame(draw_mode="detected_lines"):
    frame = get_frame_from_mjpg(STREAM_URL)
    if frame is None:
        return ""
    frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
    if ROTATE_DEGREES == 90:
        frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
    elif ROTATE_DEGREES == 180:
        frame = cv2.rotate(frame, cv2.ROTATE_180)
    elif ROTATE_DEGREES == 270:
        frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)

    vp_frame = frame.copy()
    segments = []

    if draw_mode == "extrapolated_lines":
        # Schritt 1: HoughLinesP-Linien abrufen
        detected_lines = GetHoughLinesP(vp_frame)
        
        # Schritt 2: Linien über das Bild extrapolieren
        detected_lines_extrapolated = GetHoughLinesFromP(detected_lines)
        
        # Schritt 3: In NumPy-Arrays umwandeln und zeichnen
        segments = [np.array([[x1, y1], [x2, y2]]) for x1, y1, x2, y2 in detected_lines_extrapolated]
        for l in segments:
            x1, y1 = l[0]
            x2, y2 = l[1]
            cv2.line(vp_frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 255), 1)
    else:  # detected_lines
        detected_lines = GetHoughLinesP(vp_frame)
        segments = [np.array([[x1, y1], [x2, y2]]) for x1, y1, x2, y2, *rest in detected_lines]
        for l in segments:
            x1, y1 = l[0]
            x2, y2 = l[1]
            cv2.line(vp_frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)



    vp = GetVanishingPointFromSegments(segments)
    if vp is not None:
        cv2.circle(vp_frame, tuple(vp), 6, (0, 0, 255), -1)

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
            html.Img(id="stream-img", src="", style={"width": "320px", "height": "240px", "border": "1px solid #ccc",
                                                    "transform": f"rotate({ROTATE_DEGREES}deg)",
                                                    "transform-origin": "center center"})
        ], style={"marginRight": "20px"}),

        html.Div([
            html.H3("Vanishing Point Analyse"),
            dcc.Dropdown(
                id="line-mode",
                options=[
                    {"label": "Gefilterte Linien", "value": "detected_lines"},
                    {"label": "Extrapolierte Linien", "value": "extrapolated_lines"}
                ],
                value="detected_lines",
                clearable=False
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
    Input("line-mode", "value")
)
def update_vp(n, mode):
    return get_vp_frame(draw_mode=mode)

# ======================================================
# START SERVER
# ======================================================
if __name__ == "__main__":
    try:
        app.run_server(host="0.0.0.0", port=8050)
    except KeyboardInterrupt:
        print("Dash-App beendet.")
