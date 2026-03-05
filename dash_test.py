import dash
from dash import html, dcc, Input, Output, State
import dash_bootstrap_components as dbc
import cv2
import threading
import time
from flask import Flask, Response
from src.deepcar import DeepCar

# ==============================
# Flask + Dash Setup
# ==============================
server = Flask(__name__)
app = dash.Dash(
    __name__,
    server=server,
    external_stylesheets=[dbc.themes.DARKLY]
)

# ==============================
# DeepCar
# ==============================
deep_car = DeepCar()

# ==============================
# Globale Zustände
# ==============================
drive_flag = {
    "running": False,
    "model": "standard"
}

latest_frame = None
lock = threading.Lock()

# ==============================
# Hintergrund-Loop (Kamera + Fahren)
# ==============================
def drive_loop():
    global latest_frame

    while True:
        frame = deep_car.frame 
        if frame is None:
            continue

        with lock:
            latest_frame = frame.copy()

        if drive_flag["running"]:
            if drive_flag["model"] == "learn":
                angle = deep_car.model_ergebnis(frame)
            else:
                mask = deep_car.compute_filters(frame)
                angle = deep_car.calculate_angle_with_contours(mask)

            deep_car.drive(angle, speed=30)
        else:
            deep_car.drive(90, 0)


# Thread starten
threading.Thread(target=drive_loop, daemon=True).start()

# ==============================
# Dash Layout
# ==============================
app.layout = dbc.Container([
    dbc.Row([dbc.Col(html.H3("Camp2Code – Live Kamera & Auto"))]),

    dbc.Row([
        dbc.Col(
            html.Img(src="/camera_feed", style={"width": "100%", "border": "1px solid #444"}),
            md=8
        )
    ]),

    dbc.Row([
        dbc.Col([
            html.H5("Modell auswählen:"),
            dcc.RadioItems(
                id="model-selector",
                options=[
                    {"label": "Standard", "value": "standard"},
                    {"label": "Lernfähig", "value": "learn"}
                ],
                value="standard",
                labelStyle={"display": "inline-block", "margin-right": "20px"}
            ),
            html.Br(),
            html.Button("START", id="start-button", n_clicks=0),
            html.Button("STOP", id="stop-button", n_clicks=0, style={"margin-left": "10px"}),
            html.Div(id="status-output", style={"margin-top": "10px", "fontWeight": "bold"})
        ])
    ])
], fluid=True)

# ==============================
# Dash Callback (nur Steuerung)
# ==============================
@app.callback(
    Output("status-output", "children"),
    Input("start-button", "n_clicks"),
    Input("stop-button", "n_clicks"),
    State("model-selector", "value")
)
def control_car(start_clicks, stop_clicks, selected_model):
    ctx = dash.callback_context
    if not ctx.triggered:
        return dash.no_update

    button_id = ctx.triggered[0]["prop_id"].split(".")[0]

    if button_id == "start-button":
        drive_flag["running"] = True
        drive_flag["model"] = selected_model
        return f"🚗 Fahrt gestartet ({selected_model})"

    if button_id == "stop-button":
        drive_flag["running"] = False
        deep_car.stop()
        return "✋ Fahrt gestoppt"

# ==============================
# MJPEG Stream 
# ==============================
def generate_stream():
    while True:
        with lock:
            frame = latest_frame

        if frame is None:
            continue

        _, jpeg = cv2.imencode(".jpg", frame)
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" +
            jpeg.tobytes() +
            b"\r\n\r\n"
        )

# ==============================
# Flask Route
# ==============================
@server.route("/camera_feed")
def camera_feed():
    return Response(
        generate_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

# ==============================
# Main
# ==============================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8052, debug=False)