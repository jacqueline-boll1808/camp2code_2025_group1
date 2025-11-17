import dash
import plotly.graph_objs as go
import pandas as pd
import dash_bootstrap_components as dbc
import threading
import time

from dash import Dash, dcc, html, Input, Output, State
from src.soniccar import SonicCar

# CSV einlesen
df = pd.read_csv('Mode_1.csv')

# Auto-Objekt
sonic_car = SonicCar()

# Dash App
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

# Anfangsplot
fig = go.Figure(
    data=[
        go.Scatter(
            x=df["timestamp"],
            y=df["speed"],
            mode='lines+markers',
            hovertemplate="Speed: %{y}<br>%{x|%Y/%m/%d<br>%H:%M:%S.%L}",
        )
    ],
    layout=go.Layout(title='Speed über Zeit')
)

# Layout
app.layout = html.Div([
    dbc.Row([html.H1('Fahren mit dem Raspberry PI')]),
    dbc.Row([dcc.Graph(id='plot_speed', figure=fig)]),
    dbc.Row([html.P('Wählen Sie einen Mode')]),
    dbc.Row([dcc.Dropdown(
        id='mode',
        options=[
            {'label': 'Mode 1', 'value': 'mode1'},
            {'label': 'Mode 2', 'value': 'mode2'},
            {'label': 'Mode 3', 'value': 'mode3'},
            {'label': 'Mode 4', 'value': 'mode4'}
        ],
        placeholder='Mode auswählen'
    )]),
    dbc.Row([
        dbc.Col(html.Button('Start', id="start_button", n_clicks=0)),
        dbc.Col(html.Button('Stop', id='stop_button', n_clicks=0)),
        dbc.Col(html.Button('Speichern', id='save_button', n_clicks=0)),
    ]),
    dbc.Row([html.Div(id="status", style={"marginTop": "15px", "fontWeight": "bold"})])
])

# -------------------
# Globale Steuerung
# -------------------
running = False       # Steuert, ob der Fahrmodus aktuell aktiv ist
current_mode = None   # Speichert den gewählten Mode

# -------------------
# Thread-Funktion
# -------------------
def drive_thread_loop():
    global running, current_mode
    while True:
        if running and current_mode is not None:
            if current_mode == 'mode1':
                sonic_car.drive_mode_1()
            elif current_mode == 'mode2':
                sonic_car.drive_mode_2()
            elif current_mode == 'mode3':
                sonic_car.drive_mode_3(10)
            elif current_mode == 'mode4':
                sonic_car.drive_mode_4(10)

            # Nach Abschluss oder Stop zurücksetzen
            running = False
            current_mode = None
        time.sleep(0.1)

# -------------------
# Callbacks
# -------------------

# START Button
@app.callback(
    Output("status", "children"),
    Input("start_button", "n_clicks"),
    State("mode", "value")
)
def start_drive(n_clicks, mode):
    global running, current_mode
    if n_clicks > 0:
        if mode is None:
            return "Bitte zuerst einen Mode auswählen!"
        if running:
            return "Fahrt läuft bereits!"
        current_mode = mode
        running = True
        return f"Starte {mode}..."
    return "Bereit."

# STOP Button
@app.callback(
    Output("status", "children", allow_duplicate=True),
    Input("stop_button", "n_clicks"),
    prevent_initial_call=True
)
def stop_car(n_clicks):
    global running
    if n_clicks > 0:
        running = False        # Stoppt aktuelle Ausführung
        sonic_car.stop()       # Motoren sofort stoppen
        return "Auto gestoppt."
    return "Bereit."

# SAVE Button
@app.callback(
    Output("status", "children", allow_duplicate=True),
    Input("save_button", "n_clicks"),
    prevent_initial_call=True
)
def save_data(n_clicks):
    if n_clicks > 0:
        sonic_car.export_log("Mode_1.csv")
        return "Daten gespeichert."
    return "Bereit."

# Buttons automatisch aktivieren/deaktivieren
@app.callback(
    Output("start_button", "disabled", allow_duplicate=True),
    Output("stop_button", "disabled", allow_duplicate=True),
    Input("status", "children"),
    prevent_initial_call=True
)

def toggle_buttons(status):
    if status is None:
        return False, True  # Start aktiv, Stop deaktiviert
    if "Starte" in status:
        return True, False   # Start deaktiviert, Stop aktiv
    if "gestoppt" in status:
        return False, True   # Start aktiv, Stop deaktiviert
    return False, True



# -------------------
# App starten
# -------------------
if __name__ == "__main__":
    threading.Thread(target=drive_thread_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=8051, debug=True)
