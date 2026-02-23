# src/dash_app_2.py

from flask import Flask, Response, jsonify
from dash import Dash, html
from src.camcar_2 import CamCar

# Eine gemeinsame CamCar-Instanz (Server rechnet alles & rendert Overlay im Stream)
CAR = CamCar(
    stream_url="http://192.168.0.44:8080/?action=stream",
    frame_width=320,
    frame_height=240,
    rotate_degrees=180
)

server = Flask(__name__)
app = Dash(__name__, server=server)

# --------------------------
# MJPEG-Endpunkte
# --------------------------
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

# (Optional: Status-Endpunkt behalten für Debug/Tests; wird in der UI nicht mehr verwendet)
@server.route("/vp_status")
def vp_status():
    return jsonify(CAR.get_status())

# --------------------------
# Dash Layout (ohne Textzeile darunter)
# --------------------------
app.layout = html.Div([
    html.H2("Gefiltertes Video mit Overlay (serverseitig) + Original"),

    html.Div([
        html.Div([
            html.H3("Gefiltert (Edges) + Overlay"),
            html.Img(
                id="filtered-img",
                src="/filtered_stream",
                style={"width": "320px", "height": "240px", "border": "2px solid #0ff"}
            )
        ], style={"display": "inline-block", "marginRight": "20px"}),

        html.Div([
            html.H3("Original (rotiert)"),
            html.Img(
                src="/video_stream",
                style={"width": "320px", "border": "2px solid #888"}
            )
        ], style={"display": "inline-block"})
    ])
])

def start_dash():
    app.run_server(host="0.0.0.0", port=8050, debug=False, use_reloader=False)