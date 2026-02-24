# src/dash_app_2.py

from flask import Flask, Response, jsonify
from dash import Dash, html, dcc
from dash.dependencies import Input, Output

from src.camcar_2 import CamCar

# Eine gemeinsame CamCar-Instanz
CAR = CamCar(
    stream_url="http://192.168.0.44:8080/?action=stream",
    frame_width=320,
    frame_height=240,
    rotate_degrees=180
)

server = Flask(__name__)
app = Dash(__name__, server=server)

# ------------------- Streams -------------------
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

# Optional: Status-Endpunkt für Debug
@server.route("/vp_status")
def vp_status():
    return jsonify(CAR.get_status())

# ------------------- Layout -------------------
app.layout = html.Div([
    html.H2("Gefiltertes Video (Overlay serverseitig) + Auswahl für 2. Bild"),

    html.Div([
        # Linkes Bild: gefiltert + Overlay (Edges + Linien + VP + Crop/Ref + Text)
        html.Div([
            html.H3("Gefiltert (Edges) + Overlay"),
            html.Img(
                id="filtered-img",
                src="/filtered_stream",
                style={"width": "320px", "height": "240px", "border": "2px solid #0ff"}
            )
        ], style={"display": "inline-block", "marginRight": "20px"}),

        # Rechtes Bild: Auswahl per Dropdown (Original vs. Vorverarbeitet)
        html.Div([
            html.H3("Rechtes Bild"),
            dcc.Dropdown(
                id="right-image-select",
                options=[
                    {"label": "Original (real)", "value": "original"},
                    {"label": "Vorverarbeitet (vor Edge/Line)", "value": "preproc"},
                ],
                value="original",
                clearable=False,
                style={"width": "280px", "marginBottom": "8px"}
            ),
            html.Img(
                id="right-img",
                src="/video_stream",
                style={"width": "320px", "height": "240px", "border": "2px solid #888"}
            )
        ], style={"display": "inline-block"})
    ])
])

# ------------------- Callback -------------------
@app.callback(
    Output("right-img", "src"),
    Input("right-image-select", "value")
)
def switch_right_image(mode):
    if mode == "preproc":
        return "/preproc_stream"
    # default: original
    return "/video_stream"

def start_dash():
    # Debug & Reloader aus, Threads stabil halten
    app.run_server(host="0.0.0.0", port=8050, debug=False, use_reloader=False)