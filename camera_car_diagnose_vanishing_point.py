import dash
from dash import html, dcc
from dash.dependencies import Input, Output
import subprocess
import cv2
import base64
import os
import signal
import sys
import numpy as np
import math


# ======================================================
# Kamera Setup
# ======================================================
cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
FRAME_WIDTH = 320
FRAME_HEIGHT = 240
ROTATE_DEGREES = 180


def rotate_frame(frame, angle):
    (h, w) = frame.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(frame, M, (w, h))


# ======================================================
# VANISHING-POINT FUNKTIONEN
# ======================================================
REJECT_DEGREE_TH = 4.0


def FilterLines(Lines):
    FinalLines = []

    for Line in Lines:
        [[x1, y1, x2, y2]] = Line

        if x1 != x2:
            m = (y2 - y1) / (x2 - x1)
        else:
            m = 100000000
        c = y2 - m * x2

        theta = abs(math.degrees(math.atan(m)))

        if REJECT_DEGREE_TH <= theta <= (90 - REJECT_DEGREE_TH):
            l = math.sqrt((y2 - y1) ** 2 + (x2 - x1) ** 2)
            FinalLines.append([x1, y1, x2, y2, m, c, l])

    if len(FinalLines) > 15:
        FinalLines = sorted(FinalLines, key=lambda x: x[-1], reverse=True)[:15]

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

    VanP = None
    MinErr = 1e15

    for i in range(len(Lines)):
        for j in range(i + 1, len(Lines)):
            m1, c1 = Lines[i][4], Lines[i][5]
            m2, c2 = Lines[j][4], Lines[j][5]

            if m1 == m2:
                continue

            x0 = (c1 - c2) / (m2 - m1)
            y0 = m1 * x0 + c1

            err = 0
            for k in range(len(Lines)):
                m, c = Lines[k][4], Lines[k][5]
                m_ = -1 / m
                c_ = y0 - m_ * x0

                x_ = (c - c_) / (m_ - m)
                y_ = m_ * x_ + c_

                l = math.sqrt((y_ - y0)**2 + (x_ - x0)**2)
                err += l ** 2

            err = math.sqrt(err)

            if err < MinErr:
                MinErr = err
                VanP = (int(x0), int(y0))

    return VanP


# ======================================================
# Kamera Frames + Vanishing-Point erzeugen
# ======================================================
def get_camera_frames():
    ret, frame = cap.read()
    if not ret:
        return None, None, None

    frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
    frame = rotate_frame(frame, ROTATE_DEGREES)

    # Farbbild
    _, buf_color = cv2.imencode(".jpg", frame)
    src_color = "data:image/jpeg;base64," + base64.b64encode(buf_color).decode()

    # Graubild
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray_rgb = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    _, buf_gray = cv2.imencode(".jpg", gray_rgb)
    src_gray = "data:image/jpeg;base64," + base64.b64encode(buf_gray).decode()

    # --------------------------------------------------------------
    # VANISHING-POINT BILD → ersetzt coarse
    # --------------------------------------------------------------
    vp_frame = frame.copy()

    Lines = GetLines(vp_frame)
    VP = GetVanishingPoint(Lines)

    # Linien einzeichnen
    for L in Lines:
        x1, y1, x2, y2 = L[:4]
        cv2.line(vp_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

    # Vanishing Point einzeichnen
    if VP is not None:
        cv2.circle(vp_frame, VP, 6, (0, 0, 255), -1)

    # VP-Bild kodieren
    _, buf_vp = cv2.imencode(".jpg", vp_frame)
    src_vp = "data:image/jpeg;base64," + base64.b64encode(buf_vp).decode()

    return src_color, src_gray, src_vp



# ======================================================
# DASH APP
# ======================================================
app = dash.Dash(__name__)

app.layout = html.Div([
    html.H2("Kamera + Vanishing Point Dashboard"),

    html.Button("lsof /dev/video0", id="lsof-btn"),
    html.Button("stop mjpg-streamer", id="stop-btn"),
    html.Button("start mjpg-streamer", id="start-btn"),
    html.Button("EXIT", id="exit-btn", style={"backgroundColor": "red", "color": "white"}),

    dcc.Checklist(
        id="show-camera",
        options=[
            {"label": "Farbbild", "value": "color"},
            {"label": "Graustufen", "value": "gray"},
            {"label": "Vanishing-Point", "value": "vp"}
        ],
        value=[]
    ),

    html.Div(id="command-output", style={"whiteSpace": "pre"}),
    html.Br(),

    html.Div([
        html.Img(id="color-img", style={"width":"320px", "height":"auto", "marginRight":"10px"}),
        html.Img(id="gray-img", style={"width":"320px", "height":"auto", "marginRight":"10px"}),
        html.Img(id="coarse-img", style={"width":"320px", "height":"auto"})
    ], style={"display":"flex", "marginTop":"10px"})

])


# ======================================================
# CALLBACK
# ======================================================
@app.callback(
    [Output("command-output", "children"),
     Output("color-img", "src"),
     Output("gray-img", "src"),
     Output("coarse-img", "src")],
    [Input("lsof-btn", "n_clicks"),
     Input("stop-btn", "n_clicks"),
     Input("start-btn", "n_clicks"),
     Input("exit-btn", "n_clicks"),
     Input("show-camera", "value")]
)
def handle_buttons(lsof, stop, start, exit, show_camera):
    ctx = dash.callback_context
    src_color = ""
    src_gray = ""
    src_vp = ""

    # Live-Bild holen
    if any(s in show_camera for s in ["color", "gray", "vp"]):
        color, gray, vp = get_camera_frames()

        if "color" in show_camera:
            src_color = color
        if "gray" in show_camera:
            src_gray = gray
        if "vp" in show_camera:
            src_vp = vp

    # Button-Steuerung
    if ctx.triggered:
        btn = ctx.triggered[0]["prop_id"].split(".")[0]

        if btn == "lsof-btn":
            try:
                out = subprocess.check_output(["lsof", "/dev/video0"], text=True)
                return out if out.strip() else "Keine Prozesse blockieren /dev/video0", src_color, src_gray, src_vp
            except:
                return "Keine Prozesse blockieren /dev/video0", src_color, src_gray, src_vp

        if btn == "stop-btn":
            subprocess.run(["sudo", "systemctl", "stop", "mjpg-streamer"])
            return "mjpg-streamer gestoppt.", src_color, src_gray, src_vp

        if btn == "start-btn":
            subprocess.run(["sudo", "systemctl", "start", "mjpg-streamer"])
            return "mjpg-streamer gestartet.", src_color, src_gray, src_vp

        if btn == "exit-btn":
            os.kill(os.getpid(), signal.SIGINT)

    return "Bereit.", src_color, src_gray, src_vp



# ======================================================
# START SERVER
# ======================================================
if __name__ == "__main__":
    try:
        app.run_server(host="0.0.0.0", port=8050)
    except KeyboardInterrupt:
        print("Dash-App beendet.")
        sys.exit()
