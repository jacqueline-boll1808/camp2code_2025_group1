import dash
from dash import html, dcc
from dash.dependencies import Input, Output
import subprocess

STREAM_URL = "http://192.168.0.44:8080/?action=stream"

app = dash.Dash(__name__)

def service_running():
    try:
        status = subprocess.check_output(
            ["systemctl", "is-active", "mjpg-streamer"],
            text=True
        ).strip()
        return status == "active"
    except:
        return False

app.layout = html.Div([
    html.H1("Kamera Stream Kontrolle"),

    html.Button("Stream STARTEN", id="start-btn", n_clicks=0, style={"margin": "10px"}),
    html.Button("Stream STOPPEN", id="stop-btn", n_clicks=0, style={"margin": "10px"}),

    html.Div(id="status", style={"margin": "20px", "fontSize": "20px"}),

    html.Img(
        id="stream-img",
        src="",
        style={
            "width": "640px",
            "height": "480px",
            "border": "1px solid #ccc",
            # Hier wird das Bild um 90 Grad gedreht
            "transform": "rotate(180deg)",
            "transform-origin": "center center"
        }
    )
])

@app.callback(
    Output("status", "children"),
    Output("stream-img", "src"),
    Input("start-btn", "n_clicks"),
    Input("stop-btn", "n_clicks")
)
def control(start, stop):
    ctx = dash.callback_context

    if ctx.triggered:
        btn = ctx.triggered[0]["prop_id"].split(".")[0]
        if btn == "start-btn":
            subprocess.run(["sudo", "systemctl", "start", "mjpg-streamer"])
        elif btn == "stop-btn":
            subprocess.run(["sudo", "systemctl", "stop", "mjpg-streamer"])

    running = service_running()

    if running:
        return "🟢 Stream läuft", STREAM_URL
    else:
        return "🔴 Stream gestoppt", ""

if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=8050, debug=False)
