import dash
from dash import html
from dash.dependencies import Input, Output
import subprocess

# Dash App
app = dash.Dash(__name__)

app.layout = html.Div([
    html.H2("Kamera-Check Dashboard"),
    
    html.Button("lsof /dev/video0", id="lsof-btn", n_clicks=0, style={"margin": "10px"}),
    html.Button("systemctl stop mjpg-streamer", id="stop-btn", n_clicks=0, style={"margin": "10px"}),
    
    html.Div(id="command-output", style={"whiteSpace": "pre", "fontFamily": "monospace", "marginTop": "20px"})
])

@app.callback(
    Output("command-output", "children"),
    Input("lsof-btn", "n_clicks"),
    Input("stop-btn", "n_clicks")
)
def run_command(lsof_clicks, stop_clicks):
    ctx = dash.callback_context
    if not ctx.triggered:
        return "Noch keine Aktion ausgeführt."
    
    button_id = ctx.triggered[0]['prop_id'].split('.')[0]

    if button_id == "lsof-btn":
        try:
            output = subprocess.check_output(["lsof", "/dev/video0"], text=True)
            if output.strip() == "":
                return "Keine Prozesse blockieren /dev/video0"
            return output
        except subprocess.CalledProcessError as e:
            return f"Fehler beim Ausführen: {e}"
    elif button_id == "stop-btn":
        try:
            subprocess.run(["sudo", "systemctl", "stop", "mjpg-streamer"])
            return "mjpg-streamer gestoppt."
        except Exception as e:
            return f"Fehler: {e}"
    else:
        return "Unbekannte Aktion."

if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=8050)
