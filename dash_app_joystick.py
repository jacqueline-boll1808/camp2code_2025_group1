import dash
import threading
import dash_bootstrap_components as dbc
from dash import Dash, dcc, html, Input, Output, State, dash_table
import plotly.graph_objs as go
from threading import Thread
import logging
import dash_daq as daq
import pandas as pd
from collections import deque

from src.soniccar import SonicCar

# Logging konfigurieren (nur echte Fehler anzeigen)
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

# SonicCar-Instanz
car = SonicCar()

# Globale Variablen
stop_event = threading.Event()
mode_status_flag = 'idle'
# x_data = []
# y_data = []
# y2_data = []

x_data = deque(maxlen=500)
y_data = deque(maxlen=500)
y2_data = deque(maxlen=500)

legende_dash_plot = ["speed", "steering_angle", "direction"]
#return [datetime.now(), self.speed, self.steering_angle, self.direction]  

# Dash App erstellen
app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

app.layout = html.Div([
    html.H1('Raspberry PI Car Live'),

    # Erste Zeile: Joystick und Gauge nebeneinander
    dbc.Row([
        dbc.Col([
            daq.Joystick(
                id='my-joystick-1',
                label="RaspberryPi-Joystick",
                size=150
            ),
            html.Div(id='joystick-output')
        ], width=6),

        dbc.Col([
            daq.Gauge(
                id='speed-gauge',
                label="Geschwindigkeit",
                min=0,
                max=100,
                value=0,
                size=200
            )
        ], width=6)
    ], style={'margin-bottom': '20px'}),

    # Dropdown + Distance Input nebeneinander
    dbc.Row([
        dbc.Col([
            dcc.Dropdown(
                id='mode',
                options=[{'label': m, 'value': m} for m in ['mode1', 'mode2', 'mode3', 'mode4', 'mode5', 'mode6', 'mode7']],
                placeholder='Mode auswählen'
            )
        ], width=6),

        dbc.Col([
            dcc.Input(
                id='distance_input',
                type='number',
                placeholder='Distanz (cm)',
                min=1,
                step=1,
                style={'width': '100%'}
            )
        ], width=6)
    ]),


    # Buttons
    dbc.Row([
        dbc.Col(html.Button('Start', id="start_button", className="btn btn-success")),
        dbc.Col(html.Button('Stop', id='stop_button', className="btn btn-danger")),
    ], style={'margin-bottom': '20px'}),

    # Statusanzeige
    html.Div(id='status_text', style={'margin-top': '20px', 'font-weight': 'bold'}),

    # Live-Graph
    dcc.Graph(id='live-graph'),

    html.Div(id='driving_stats', style={'margin-top': '20px', 'font-weight': 'bold'}),

    # Interval für Updates
    dcc.Interval(id='interval', interval=1000, n_intervals=0),
    dcc.Interval(id='interval-component', interval=1000, n_intervals=0)
])

# Fahrmodus ausführen
# def run_mode(mode):
#     global mode_status_flag
#     if mode == 'mode1':
#         car.drive_mode_1()
#     elif mode == 'mode2':
#         car.drive_mode_2()
#     elif mode == 'mode3':
#         car.drive_mode_3(10)
#     elif mode == 'mode4':
#         car.drive_mode_4(10)
#     elif mode == 'manuell':
#         car.manuelles_fahren(90, 0)
    #mode_status_flag = 'finished'
def run_mode(mode, distance):
    global mode_status_flag
    mode_status_flag = 'running'
    try:
        if mode == 'mode1':
            car.drive_mode_1(stop_event)
        elif mode == 'mode2':
            car.drive_mode_2(stop_event)
        elif mode == 'mode3':
            car.drive_mode_3(stop_event, distance)
        elif mode == 'mode4':
            car.drive_mode_4(stop_event, distance)
        # elif mode == 'manuell':
        #     # Für manuelles Fahren ggf. andere Logik
        #     car.manuelles_fahren()
    except Exception as e:
        print(f"Fehler in run_mode: {e}")
    finally:
        mode_status_flag = 'finished'
        car.stop()


# # @app.callback(Output('speed-gauge', 'value'), 
# #               Input('interval-component', 'n_intervals'))
# @app.callback(Output('speed-gauge', 'value'),   
#                 Input('my-joystick-1', 'angle'),
#                 Input('my-joystick-1', 'force'))
# def update_gauge(angle, force):
#     return force*50

@app.callback(
    Output('joystick-output', 'children'),
    Input('my-joystick-1', 'angle'),
    Input('my-joystick-1', 'force')
)
def update_output(angle, force):
    global mode_status_flag

    if angle is None or force is None:
        return "Warte auf Joystick-Daten..."
    else:
        if force > 0.1:
            mode_status_flag = 'manuell'
        else:
            mode_status_flag = 'idle'
    try:
        #car.fahrbereitschaft = True
        #car.drive(max(180-angle, 135), force*50)
        gauge_value = int(force * 50)
        #car.manuelles_fahren(int(max(min(180-angle, 135), 45)), gauge_value)
        Thread(target=car.manuelles_fahren, args=(int(max(min(180-angle, 135), 45)),gauge_value,), daemon=True).start()
        # Gauge-Wert berechnen (z. B. force * 100)
        
    except Exception as e:
        return f"Fehler beim Fahren: {e}"
    
    return [f'Angle is {angle}', html.Br(), f'Force is {force}']

# Callback: Start/Stop
@app.callback(
    Output('status_text', 'children'),
    Input('start_button', 'n_clicks'),
    Input('stop_button', 'n_clicks'),
    State('mode', 'value'),
    State('distance_input', 'value'),
    prevent_initial_call=True
)
def handle_buttons(start_clicks, stop_clicks, mode, distance):
    global mode_status_flag
    ctx = dash.callback_context
    if not ctx.triggered:
        return "Status: Bereit"

    triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]

    if triggered_id == 'stop_button':
        #car.fahrbereitschaft = False
        stop_event.set()
        car.stop()
        mode_status_flag = 'stopped'
        return "Status: Gestoppt"

    if triggered_id == 'start_button' and mode:
        #car.fahrbereitschaft = True
        stop_event.clear()
        mode_status_flag = 'running'
        distance = int(distance) if distance else 10  # Fallback auf 10 cm
        Thread(target=run_mode, args=(mode, distance), daemon=True).start()
        return f"Status: Fährt ({mode})"


    return "Bitte Mode auswählen!"

# Callback: Buttons aktivieren/deaktivieren
@app.callback(
    Output('start_button', 'disabled'),
    Output('stop_button', 'disabled'),
    Input('interval', 'n_intervals')
)
def update_buttons(n):
    global mode_status_flag
    print(f'Aktueller status: {mode_status_flag}')
    if mode_status_flag == 'running':
        return True, False
    elif mode_status_flag == 'stopped':
        #print("stopped run_mode")
        #mode_status_flag = 'idle'
        return False, True
    elif mode_status_flag == 'finished':
        #print("finished run_mode")
        mode_status_flag = 'idle'
        return False, True
    elif mode_status_flag == 'manuell':
        #print('manual mode')
        return True, True
    return False, True

# Live-Graph aktualisieren
@app.callback(
    Output('live-graph', 'figure'),
    Output('speed-gauge', 'value'),
    Input('interval-component', 'n_intervals')
)
def update_graph(n):
    global x_data, y_data, y2_data
    gauge_value = 0
    try:
        #latest = car.get_log()  # Direkt car.get_log()
        latest = car.collect_data()
        #print("DEBUG Letzte Messwerte:", latest)  # Debug-Ausgabe
        gauge_value = int(latest[1])

        x_data.append(latest[0])
        y_data.append(latest[1])
        y2_data.append(latest[2])

        # Begrenzung auf die letzten 500 Punkte
        if len(x_data) > 500:
            x_data = x_data[-500:]
            y_data = y_data[-500:]
            y2_data = y2_data[-500:]
            
    except Exception as e:
        print(f"Fehler in update_graph: {e}")

    # Immer eine Figur zurückgeben
    fig = go.Figure()
    if x_data and y_data:
        # fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='lines+markers', name=legende_dash_plot[0]))
        # fig.add_trace(go.Scatter(x=x_data, y=y2_data, mode='lines+markers', name=legende_dash_plot[1]))
        fig.add_trace(go.Scatter(x=list(x_data), y=list(y_data), mode='lines+markers', name=legende_dash_plot[0]))
        fig.add_trace(go.Scatter(x=list(x_data), y=list(y2_data), mode='lines+markers', name=legende_dash_plot[1]))
    fig.update_layout(title="Live-Daten von SonicCar", xaxis_title="Zeit", yaxis_title="Messwert")
    return fig, gauge_value


from dash import dash_table

from dash import html
from dash import dash_table

@app.callback(
    Output('driving_stats', 'children'),
    Input('interval-component', 'n_intervals')
)
def update_driving_stats(n):
    try:
        # Konvertiere alle Spalten in numerisch
        df_numeric = car.driving_dataframe.apply(pd.to_numeric, errors='coerce')

        # Entferne die erste Spalte 'timestamp', falls vorhanden
        if 'timestamp' in df_numeric.columns:
            df_numeric = df_numeric.drop(columns=['timestamp'])

        # Berechne min, mean, max, std für jede Spalte
        stats = pd.DataFrame({
            'Min': df_numeric.min(),
            'Mean': df_numeric.mean(),
            'Max': df_numeric.max(),
            'Std': df_numeric.std()
        })

        # Transponieren, damit Spaltennamen als erste Spalte erscheinen
        stats = stats.T.reset_index().rename(columns={'index': 'Metric'})

        # Erstelle Dash DataTable mit fester Spaltenbreite
        table = dash_table.DataTable(
            columns=[{"name": col, "id": col} for col in stats.columns],
            data=stats.to_dict('records'),
            style_table={'overflowX': 'auto'},
            style_cell={
                'textAlign': 'center',
                'minWidth': '100px', 'width': '100px', 'maxWidth': '100px'
            },
            style_header={'fontWeight': 'bold'}
        )

        return html.Div([table], style={'margin-top': '20px'})

    except Exception as e:
        return f"Keine Daten verfügbar: {e}"



# App starten
if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=8050, debug=True)