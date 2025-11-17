import dash
import plotly.graph_objs as go
import pandas as pd
import dash_bootstrap_components as dbc
from threading import Thread
from dash import Dash, dcc, html, Input, Output, State

from src.soniccar import SonicCar

# Daten laden
df = pd.read_csv('Mode_1.csv')
sonic_car = SonicCar()

app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

fig = go.Figure(
    data=[go.Scatter(x=df["timestamp"], y=df["speed"], mode='lines+markers')],
    layout=go.Layout(title='Speed über Zeit')
)

# Globale Variable für Status
mode_status_flag = 'idle'

app.layout = html.Div([
    dbc.Row([html.H1('Rasperry PI Car Live')]),
    dbc.Row([dcc.Graph(id='plot_speed', figure=fig)]),

    dbc.Row([dcc.Dropdown(
        id='mode',
        options=['mode1', 'mode2', 'mode3', 'mode4'],
        placeholder='Mode auswählen'
    )]),

    dbc.Row([
        dbc.Col(html.Button('Start', id="start_button")),
        dbc.Col(html.Button('Stop', id='stop_button')),
    ]),

    html.Div(id='status_text', style={'margin-top': '20px', 'font-weight': 'bold'}),
    dcc.Interval(id='interval', interval=1000, n_intervals=0)
])

# Fahrmodus ausführen
def run_mode(mode):
    global mode_status_flag
    if mode == 'mode1':
        sonic_car.drive_mode_1()
    elif mode == 'mode2':
        sonic_car.drive_mode_2()
    elif mode == 'mode3':
        sonic_car.drive_mode_3(10)
    elif mode == 'mode4':
        sonic_car.drive_mode_4(10)
    # Nach Abschluss Status zurücksetzen
    mode_status_flag = 'finished'

# Callback: Start/Stop
@app.callback(
    Output('status_text', 'children'),
    Input('start_button', 'n_clicks'),
    Input('stop_button', 'n_clicks'),
    State('mode', 'value'),
    prevent_initial_call=True
)
def handle_buttons(start_clicks, stop_clicks, mode):
    global mode_status_flag
    ctx = dash.callback_context
    if not ctx.triggered:
        return "Status: Bereit"

    triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]

    if triggered_id == 'stop_button':
        sonic_car.stop()
        mode_status_flag = 'idle'
        return "Status: Gestoppt"

    if triggered_id == 'start_button' and mode:
        mode_status_flag = 'running'
        Thread(target=run_mode, args=(mode,), daemon=True).start()
        return f"Status: Fährt ({mode})"

    return "Bitte Mode auswählen!"

# Callback: Polling für Buttons
@app.callback(
    Output('start_button', 'disabled'),
    Output('stop_button', 'disabled'),
    Input('interval', 'n_intervals')
)
def update_buttons(n):
    global mode_status_flag
    if mode_status_flag == 'running':
        return True, False
    elif mode_status_flag == 'finished':
        mode_status_flag = 'idle'
        return False, True
    return False, True
import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.graph_objs as go
import time
import logging

# nur echte Fehler anzeigen, keine POST-Meldungen
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

# Dash App erstellen
app = dash.Dash(__name__)

# Startdaten
x_data = []
y_data = []

app.layout = html.Div([
    html.H1("Live-Daten von Hauptprogramm"),
    
    dcc.Graph(id='live-graph'),
    
    # Interval für Updates
    dcc.Interval(
        id='interval-component',
        interval=1000,  # 1 Sekunde
        n_intervals=0
    )
])

@app.callback(
    Output('live-graph', 'figure'),
    Input('interval-component', 'n_intervals')
)
def update_graph(n):
    # Globale Daten abrufen
    global x_data, y_data
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='lines+markers'))
    return fig

# Funktion zum Starten der App
def run_dash():
    app.run_server(debug=False, use_reloader=False)  # reloader=False, wenn Threading verwendet wird

if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=8050, debug=True)