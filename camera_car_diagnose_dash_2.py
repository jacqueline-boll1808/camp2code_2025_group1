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

# ----------------------------
# Kamera initialisieren
# ----------------------------
cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
FRAME_WIDTH = 320
FRAME_HEIGHT = 240

# ----------------------------
# Rotation einstellen
# ----------------------------
ROTATE_DEGREES = 180  # 0, 90, 180, -90

# ----------------------------
# Parameter für grobe Pixel
# ----------------------------
COARSE_WIDTH = 40
COARSE_HEIGHT = 30

# ----------------------------
# ROIs definieren (Pixelhöhe vom unteren Bildrand)
# ----------------------------
ROI_NAH = 30
ROI_MITTEL = 80
ROI_WEIT = 140

# ----------------------------
# Linienerkennung
LINE_INVERT = False # False: Schwarze Linie
THRESH_VAL_NORMAL = 50
THRESH_VAL_INVERT = 200

def rotate_frame(frame, angle):
    (h, w) = frame.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(frame, M, (w, h))
    return rotated

def get_camera_frames():
    ret, frame = cap.read()
    if not ret:
        return None, None, None, {}

    frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
    frame = rotate_frame(frame, ROTATE_DEGREES)

    # -------------------
    # Farbbild Base64
    # -------------------
    _, buffer_color = cv2.imencode('.jpg', frame)
    src_color = f"data:image/jpeg;base64,{base64.b64encode(buffer_color).decode()}"

    # -------------------
    # Graustufenbild
    # -------------------
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray_rgb = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    _, buffer_gray = cv2.imencode('.jpg', gray_rgb)
    src_gray = f"data:image/jpeg;base64,{base64.b64encode(buffer_gray).decode()}"

    # -------------------
    # Grob gepixeltes Graustufenbild
    # -------------------
    small = cv2.resize(gray, (COARSE_WIDTH, COARSE_HEIGHT), interpolation=cv2.INTER_NEAREST)
    coarse = cv2.resize(small, (FRAME_WIDTH, FRAME_HEIGHT), interpolation=cv2.INTER_NEAREST)
    coarse = cv2.cvtColor(coarse, cv2.COLOR_GRAY2BGR)

    roi_info = {}
    y_bottom = FRAME_HEIGHT
    mid_x = FRAME_WIDTH // 2

    # -------------------
    # ROIs definieren
    # -------------------
    rois = {
        "nah_links":    (y_bottom - ROI_NAH, y_bottom, 0, mid_x-1, (0,0,255)),
        "mittel_links": (y_bottom - ROI_MITTEL, y_bottom - ROI_NAH, 0, mid_x-1, (0,255,0)),
        "fern_links":   (y_bottom - ROI_WEIT, y_bottom - ROI_MITTEL, 0, mid_x-1, (255,0,0)),
        "nah_rechts":    (y_bottom - ROI_NAH, y_bottom, mid_x, FRAME_WIDTH-1, (0,128,255)),
        "mittel_rechts": (y_bottom - ROI_MITTEL, y_bottom - ROI_NAH, mid_x, FRAME_WIDTH-1, (0,255,255)),
        "fern_rechts":   (y_bottom - ROI_WEIT, y_bottom - ROI_MITTEL, mid_x, FRAME_WIDTH-1, (255,0,255))
    }

    scale_x = FRAME_WIDTH / COARSE_WIDTH
    scale_y = FRAME_HEIGHT / COARSE_HEIGHT

    for name, (y1, y2, x1, x2, color) in rois.items():
        # ROI-Rahmen auf coarse-Bild
        cv2.rectangle(coarse, (x1, y1), (x2, y2-1), color, 1)

        # Koordinaten auf kleine Auflösung umrechnen
        small_y1 = int(y1 / scale_y)
        small_y2 = int(y2 / scale_y)
        small_x1 = int(x1 / scale_x)
        small_x2 = int(x2 / scale_x)
        roi_small = small[small_y1:small_y2, small_x1:small_x2]

        # Threshold
        if LINE_INVERT:
            _, thresh = cv2.threshold(roi_small, THRESH_VAL_INVERT, 255, cv2.THRESH_BINARY_INV)
        else:
            _, thresh = cv2.threshold(roi_small, THRESH_VAL_NORMAL, 255, cv2.THRESH_BINARY)

        # -------------------
        # Median pro ROI berechnen
        # -------------------
        median_per_row = []

        for row in range(thresh.shape[0]):
            xs = [col for col in range(thresh.shape[1]) if thresh[row, col] == 0]
            if xs:
                median_per_row.append(np.median(xs))

        # Rote Punkte zeichnen
        for row in range(thresh.shape[0]):
            for col in range(thresh.shape[1]):
                if thresh[row, col] == 0:
                    cx_global = int((small_x1 + col + 0.5) * scale_x)
                    cy_global = int((small_y1 + row + 0.5) * scale_y)
                    cv2.circle(coarse, (cx_global, cy_global), 1, (0,0,255), -1)

        # Mittellinie des ROI (weiß)
        mid_roi_x = x1 + (x2 - x1) // 2
        cv2.line(coarse, (mid_roi_x, y1), (mid_roi_x, y2-1), (255, 255, 255), 1)

        # Median-Linie (hellblau)
        if median_per_row:
            median_x_small = int(np.median(median_per_row))
            median_x = int((small_x1 + median_x_small + 0.5) * scale_x)
            error = mid_x - median_x
            roi_info[name] = (median_x, error)
            cv2.line(coarse, (median_x, y1), (median_x, y2-1), (255, 255, 128), 2)
        else:
            roi_info[name] = (None, None)

    _, buffer_coarse = cv2.imencode('.jpg', coarse)
    src_coarse = f"data:image/jpeg;base64,{base64.b64encode(buffer_coarse).decode()}"

    return src_color, src_gray, src_coarse, roi_info

# ----------------------------
# Dash App
# ----------------------------
app = dash.Dash(__name__)
app.layout = html.Div([
    html.H2("Kamera-Check Dashboard"),

    html.Button("lsof /dev/video0", id="lsof-btn", n_clicks=0, style={"margin": "5px"}),
    html.Button("systemctl stop mjpg-streamer", id="stop-btn", n_clicks=0, style={"margin": "5px"}),
    html.Button("systemctl start mjpg-streamer", id="start-btn", n_clicks=0, style={"margin": "5px"}),
    html.Button("App beenden", id="exit-btn", n_clicks=0, style={"margin": "5px", "backgroundColor":"red", "color":"white"}),

    html.Br(),
    dcc.Checklist(
        options=[
            {"label": "Live-Kamera Farbbild anzeigen", "value": "color"},
            {"label": "Graustufenbild anzeigen", "value": "gray"},
            {"label": "Grob gepixeltes Graustufenbild mit ROIs anzeigen", "value": "coarse"}
        ],
        value=[],
        id="show-camera"
    ),

    html.Div(id="command-output", style={"whiteSpace": "pre", "fontFamily": "monospace", "marginTop": "10px"}),
    html.Div(id="roi-output", style={"whiteSpace": "pre", "fontFamily": "monospace", "marginTop": "10px"}),

    html.Div([
        html.Img(id="color-img", style={"width":"320px", "marginRight":"10px"}),
        html.Img(id="gray-img", style={"width":"320px", "marginRight":"10px"}),
        html.Img(id="coarse-img", style={"width":"640px"})
    ], style={"display":"flex", "marginTop":"10px"})
])

# ----------------------------
# Callback
# ----------------------------
@app.callback(
    [Output("command-output", "children"),
     Output("roi-output", "children"),
     Output("color-img", "src"),
     Output("gray-img", "src"),
     Output("coarse-img", "src")],
    [Input("lsof-btn", "n_clicks"),
     Input("stop-btn", "n_clicks"),
     Input("start-btn", "n_clicks"),
     Input("exit-btn", "n_clicks"),
     Input("show-camera", "value")]
)
def handle_buttons(lsof_clicks, stop_clicks, start_clicks, exit_clicks, show_camera):
    ctx = dash.callback_context
    src_color = ""
    src_gray = ""
    src_coarse = ""
    roi_text = ""

    if "color" in show_camera or "gray" in show_camera or "coarse" in show_camera:
        color_frame, gray_frame, coarse_frame, roi_info = get_camera_frames()
        if "color" in show_camera and color_frame:
            src_color = color_frame
        if "gray" in show_camera and gray_frame:
            src_gray = gray_frame
        if "coarse" in show_camera and coarse_frame:
            src_coarse = coarse_frame

        roi_lines = []
        for name, (cx, error) in roi_info.items():
            if cx is not None:
                roi_lines.append(f"{name.upper()}: cx={cx}, Fehler={error}")
            else:
                roi_lines.append(f"{name.upper()}: Linie nicht erkannt")
        roi_text = "\n".join(roi_lines)

    if ctx.triggered:
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]
        if button_id == "lsof-btn":
            try:
                output = subprocess.check_output(["lsof", "/dev/video0"], text=True, stderr=subprocess.DEVNULL)
                if output.strip() == "":
                    return "Keine Prozesse blockieren /dev/video0", roi_text, src_color, src_gray, src_coarse
                return output, roi_text, src_color, src_gray, src_coarse
            except subprocess.CalledProcessError:
                return "Keine Prozesse blockieren /dev/video0", roi_text, src_color, src_gray, src_coarse
        elif button_id == "stop-btn":
            subprocess.run(["sudo","systemctl","stop","mjpg-streamer"])
            return "mjpg-streamer gestoppt.", roi_text, src_color, src_gray, src_coarse
        elif button_id == "start-btn":
            subprocess.run(["sudo","systemctl","start","mjpg-streamer"])
            return "mjpg-streamer gestartet.", roi_text, src_color, src_gray, src_coarse
        elif button_id == "exit-btn":
            os.kill(os.getpid(), signal.SIGINT)
            return "App wird beendet...", roi_text, src_color, src_gray, src_coarse

    return "Noch keine Aktion ausgeführt.", roi_text, src_color, src_gray, src_coarse

# ----------------------------
# Server starten
# ----------------------------
if __name__ == "__main__":
    try:
        app.run_server(host="0.0.0.0", port=8050)
    except KeyboardInterrupt:
        print("Dash-App wurde beendet.")
        sys.exit()
