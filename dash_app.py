import dash
import plotly.graph_objs as go
import pandas as pd
import dash_bootstrap_components as dbc
import threading
import time

from dash import Dash, dcc, html, Input, Output, State
from src.soniccar import SonicCar

# Auto-Objekt
sonic_car = SonicCar()

# Dash App
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

# Anfangsplot (leer)
fig = go.Figure(
    layout=go.Layout(title='Speed über Zeit')
)

# Layout
app.layout = html.Div([
    dbc.Row([html.H1('Fahren mit dem Raspberry PI')]),

    # CSV Input + Load Button
    dbc.Row([
        dbc.Col(dcc.Input(id="csv_input", type="text", placeholder="Dateiname eingeben (z.B. Mode_1.csv)")),
        dbc.Col(html.Button('Laden', id='load_button', n_clicks=0))
    ]),

    # Graph
    dbc.Row([dcc.Graph(id='plot_speed', figure=fig)]),

    # Mode Auswahl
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

    # Steuerbuttons
    dbc.Row([
        dbc.Col(html.Button('Start', id="start_button", n_clicks=0)),
        dbc.Col(html.Button('Stop', id='stop_button', n_clicks=0)),
    ]),

    dbc.Row([
        dbc.Col(dcc.Input(id="csv_save", type="text", placeholder="Dateiname eingeben (z.B. Mode_1.csv)")),
        dbc.Col(html.Button('Speichern', id='save_button', n_clicks=0))
        ]),

    dbc.Row([html.Div(id="status", style={"marginTop": "15px", "fontWeight": "bold"})])
])

# -------------------
# CSV Load Callback
# -------------------
@app.callback(
    Output("plot_speed", "figure"),
    Input("load_button", "n_clicks"),
    State("csv_input", "value"),
    prevent_initial_call=True
)
def load_csv(n_clicks, filename):
    if n_clicks > 0:
        if not filename:
            return go.Figure(layout=go.Layout(title="Bitte Dateiname eingeben!"))
        try:
            df = pd.read_csv(filename)
            # Angenommen df hat Spalten: timestamp, speed, steering_angle, ...
            fig = go.Figure()
            for col in df.columns:
                if col != "timestamp":
                    fig.add_trace(go.Scatter(
                        x=pd.to_datetime(df["timestamp"]),
                        y=df[col],
                        mode='lines+markers',
                        name=col
                    ))
            fig.update_layout(title=f"Daten aus {filename}", xaxis_title="Zeit")
            return fig
        except FileNotFoundError:
            return go.Figure(layout=go.Layout(title=f"❌ Datei '{filename}' nicht gefunden"))
        except Exception as e:
            return go.Figure(layout=go.Layout(title=f"⚠️ Fehler: {e}"))
    return go.Figure(layout=go.Layout(title="Bereit"))

# -------------------
# Star/Stop/Save-Callbacks (unverändert)
# -------------------
running = False
current_mode = None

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
            running = False
            current_mode = None
        time.sleep(0.1)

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

@app.callback(
    Output("status", "children", allow_duplicate=True),
    Input("stop_button", "n_clicks"),
    prevent_initial_call=True
)
def stop_car(n_clicks):
    global running
    if n_clicks > 0:
        running = False
        sonic_car.stop()
        return "Auto gestoppt."
    return "Bereit."


@app.callback(
    Output("status", "children", allow_duplicate=True),
    Input("save_button", "n_clicks"),
    State("csv_save", "value"),  
    prevent_initial_call=True
)

def save_data(n_clicks, filename):
    if n_clicks > 0:
        if not filename:
            return "Bitte Dateiname eingeben!"
        try:
            sonic_car.export_log(filename)
            return f"Daten in '{filename}' gespeichert."
        except Exception as e:
            return f"Fehler beim Speichern: {e}"
    return "Bereit."

@app.callback(
    Output("start_button", "disabled", allow_duplicate=True),
    Output("stop_button", "disabled", allow_duplicate=True),
    Input("status", "children"),
    prevent_initial_call=True
)
def toggle_buttons(status):
    if status is None:
        return False, True
    if "Starte" in status:
        return True, False
    if "gestoppt" in status:
        return False, True
    return False, True

# -------------------
# App starten
# -------------------
if __name__ == "__main__":
    threading.Thread(target=drive_thread_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=8051, debug=True)
