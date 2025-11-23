import dash
from dash import html, dcc
from dash.dependencies import Input, Output
import subprocess
import os
import signal
import sys

app = dash.Dash(__name__)

app.layout = html.Div([
    html.H2("Kamera-Check Dashboard (Minimalversion)"),

    html.Button("lsof /dev/video0", id="lsof-btn", n_clicks=0, style={"margin": "5px"}),
    html.Button("systemctl stop mjpg-streamer", id="stop-btn", n_clicks=0, style={"margin": "5px"}),
    html.Button("systemctl start mjpg-streamer", id="start-btn", n_clicks=0, style={"margin": "5px"}),
    html.Button("App beenden", id="exit-btn", n_clicks=0,
                style={"margin": "5px", "backgroundColor": "red", "color": "white"}),

    html.Br(),
    html.Div(id="command-output", style={
        "whiteSpace": "pre",
        "fontFamily": "monospace",
        "marginTop": "10px"
    })
])


@app.callback(
    Output("command-output", "children"),
    [
        Input("lsof-btn", "n_clicks"),
        Input("stop-btn", "n_clicks"),
        Input("start-btn", "n_clicks"),
        Input("exit-btn", "n_clicks")
    ]
)
def handle_buttons(lsof_clicks, stop_clicks, start_clicks, exit_clicks):

    ctx = dash.callback_context

    if not ctx.triggered:
        return "Noch keine Aktion ausgeführt."

    button = ctx.triggered[0]["prop_id"].split(".")[0]

    if button == "lsof-btn":
        try:
            output = subprocess.check_output(
                ["lsof", "/dev/video0"],
                text=True,
                stderr=subprocess.DEVNULL
            )
            return output if output.strip() else "Keine Prozesse blockieren /dev/video0"
        except subprocess.CalledProcessError:
            return "Keine Prozesse blockieren /dev/video0"

    if button == "stop-btn":
        subprocess.run(["sudo", "systemctl", "stop", "mjpg-streamer"])
        return "mjpg-streamer gestoppt."

    if button == "start-btn":
        subprocess.run(["sudo", "systemctl", "start", "mjpg-streamer"])
        return "mjpg-streamer gestartet."

    if button == "exit-btn":
        os.kill(os.getpid(), signal.SIGINT)
        return "Beende..."

    return "Noch keine Aktion ausgeführt."


if __name__ == "__main__":
    try:
        app.run_server(host="0.0.0.0", port=8050, debug=False)
    except KeyboardInterrupt:
        print("Dash-App beendet.")
        sys.exit()
