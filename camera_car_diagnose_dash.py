import dash
from dash import html, dcc
from dash.dependencies import Input, Output, State
import subprocess
import cv2
import base64
import os
import signal
import sys

# Kamera initialisieren
cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
FRAME_WIDTH = 320
FRAME_HEIGHT = 240

def get_camera_frame():
    ret, frame = cap.read()
    if not ret:
        return None
    frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
    _, buffer = cv2.imencode('.jpg', frame)
    return f"data:image/jpeg;base64,{base64.b64encode(buffer).decode()}"

# Dash App
app = dash.Dash(__name__)
app.layout = html.Div([
    html.H2("Kamera-Check Dashboard"),
    
    html.Button("lsof /dev/video0", id="lsof-btn", n_clicks=0, style={"margin": "5px"}),
    html.Button("systemctl stop mjpg-streamer", id="stop-btn", n_clicks=0, style={"margin": "5px"}),
    html.Button("systemctl start mjpg-streamer", id="start-btn", n_clicks=0, style={"margin": "5px"}),
    html.Button("App beenden", id="exit-btn", n_clicks=0, style={"margin": "5px", "backgroundColor":"red", "color":"white"}),
    
    html.Br(),
    dcc.Checklist(
        options=[{"label": "Kamerabild anzeigen", "value": "show"}],
        value=[],
        id="show-camera"
    ),
    
    html.Div(id="command-output", style={"whiteSpace": "pre", "fontFamily": "monospace", "marginTop": "10px"}),
    html.Img(id="camera-img", style={"marginTop": "10px", "width":"320px"})
])

@app.callback(
    [Output("command-output", "children"),
     Output("camera-img", "src")],
    [Input("lsof-btn", "n_clicks"),
     Input("stop-btn", "n_clicks"),
     Input("start-btn", "n_clicks"),
     Input("exit-btn", "n_clicks"),
     Input("show-camera", "value")]
)
def handle_buttons(lsof_clicks, stop_clicks, start_clicks, exit_clicks, show_camera):
    ctx = dash.callback_context
    camera_src = ""
    
    # Kamera optional anzeigen
    if "show" in show_camera:
        frame_src = get_camera_frame()
        if frame_src:
            camera_src = frame_src
    
    # Button-Aktionen
    if ctx.triggered:
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]
        if button_id == "lsof-btn":
            try:
                output = subprocess.check_output(["lsof", "/dev/video0"], text=True, stderr=subprocess.DEVNULL)
                if output.strip() == "":
                    return "Keine Prozesse blockieren /dev/video0", camera_src
                return output, camera_src
            except subprocess.CalledProcessError:
                return "Keine Prozesse blockieren /dev/video0", camera_src
        elif button_id == "stop-btn":
            subprocess.run(["sudo","systemctl","stop","mjpg-streamer"])
            return "mjpg-streamer gestoppt.", camera_src
        elif button_id == "start-btn":
            subprocess.run(["sudo","systemctl","start","mjpg-streamer"])
            return "mjpg-streamer gestartet.", camera_src
        elif button_id == "exit-btn":
            os.kill(os.getpid(), signal.SIGINT)
            return "App wird beendet...", camera_src

    return "Noch keine Aktion ausgeführt.", camera_src

if __name__ == "__main__":
    try:
        app.run_server(host="0.0.0.0", port=8050)
    except KeyboardInterrupt:
        print("Dash-App wurde beendet.")
        sys.exit()
