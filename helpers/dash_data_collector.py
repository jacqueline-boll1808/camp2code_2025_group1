from collections import deque
from dash import Dash, html, dcc
from dash.dependencies import Input, Output
import dash_daq as daq
import dash_bootstrap_components as dbc
import plotly.graph_objs as go
import time

class DataCollector:
    """
    Liest regelmäßig Daten von BaseCar und zeigt sie live in Dash an.
    self.latest_values enthält die aktuelle Messliste:
    [timestamp, sensor1, sensor2, sensor3]
    """

    def __init__(self, car, interval=0.5, max_points=50):
        self.car = car
        self.interval = interval
        self.max_points = max_points
        self.legende_dash_plot = ["speed", "steering_angle", "direction"]

        # Datenpuffer
        self.timestamps = deque(maxlen=max_points)
        self.sensor1 = deque(maxlen=max_points)
        self.sensor2 = deque(maxlen=max_points)
        self.sensor3 = deque(maxlen=max_points)

        # Dash-App
        self.app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

        # Layout definieren
        self.app.layout = html.Div([
            html.H1('Raspberry PI Car Live'),

            dbc.Row([
                dbc.Col([
                    daq.Knob(id='steering-bar', label="Lenkwinkel", min=-50, max=50, value=0, size=200,
                        scale={'start': -50, 'labelInterval': 20, 'interval': 10}
                    ),
                    html.Div(id='knob-result')
                ], width=4),

                dbc.Col([
                    daq.Gauge(id='speed-gauge', label="Geschwindigkeit", min=0, max=100, value=0, size=200)
                ], width=4),

                dbc.Col([
                    daq.LEDDisplay(id='direction-led', label="Richtung", value="---", size=50)
                ], width=4)
            ], style={'margin-bottom': '20px'}),

            dcc.Graph(id='live-graph'),
            dcc.Interval(id='interval-component', interval=int(self.interval * 1000), n_intervals=0)
        ])
            

            # Dropdown für Mode
            # dbc.Row([
            #     dcc.Dropdown(
            #         id='mode',
            #         options=[{'label': m, 'value': m} for m in ['mode1', 'mode2', 'mode3', 'mode4', 'mode5', 'mode6', 'mode7']],
            #         placeholder='Mode auswählen'
            #     )
            # ], style={'margin-bottom': '20px'}),

            # # Buttons
            # dbc.Row([
            #     dbc.Col(html.Button('Start', id="start_button", className="btn btn-success")),
            #     dbc.Col(html.Button('Stop', id='stop_button', className="btn btn-danger")),
            # ], style={'margin-bottom': '20px'}),

            # # Statusanzeige
            # html.Div(id='status_text', style={'margin-top': '20px', 'font-weight': 'bold'}),

            # Live-Graph
        #     dcc.Graph(id='live-graph'),

        #     # Interval für Updates
        #     dcc.Interval(id='interval-component', interval=int(self.interval * 1000), n_intervals=0)
        # ])

        # Callback für den Graph
        self.app.callback(
            Output('live-graph', 'figure'),
            Output('speed-gauge', 'value'),
            Output('steering-bar', 'value'),
            Output('knob-result', 'children'),
            Output('direction-led', 'value'),
            Input('interval-component', 'n_intervals')
        )(self.update_graph)

    def update_graph(self, n):
        # Erzeugt die Plotly-Grafik aus den gespeicherten Daten
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor1), mode='lines', name='Speed'))
        fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor2), mode='lines', name='Steering'))
        fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor3), mode='lines', name='Direction'))

        fig.update_layout(title='Live Vehicle Data', xaxis_title='Time', yaxis_title='Values')
        gauge_value = int(self.sensor1[-1]) if self.sensor1 else 0
        steering_value = int(self.sensor2[-1] - 90) if self.sensor2 else 0
        steering_text = f"Lenkwinkel: {steering_value}"
        direction_value = str(self.sensor3[-1]) if self.sensor3 else "--"
        return fig, gauge_value, steering_value, steering_text, direction_value

    def run(self):
        """Endlosschleife: collect_data() alle interval Sekunden aufrufen."""
        print("[DataCollector] Starte Datensammlung …")
        try:
            while True:
                latest_measure = self.car.collect_data()  # Holt die aktuelle Messung direkt
                # Erwartet: [timestamp, speed, steering_angle, direction]

                if latest_measure.any():
                    self.timestamps.append(latest_measure[0])
                    self.sensor1.append(latest_measure[1])
                    self.sensor2.append(latest_measure[2])
                    self.sensor3.append(latest_measure[3])

                time.sleep(self.interval)
        except KeyboardInterrupt:
            print("[DataCollector] Datensammlung gestoppt.")