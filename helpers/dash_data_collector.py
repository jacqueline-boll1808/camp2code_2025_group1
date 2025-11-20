from collections import deque
from dash import Dash, html, dcc, dash_table
from dash.dependencies import Input, Output
import dash_daq as daq
import dash_bootstrap_components as dbc
import plotly.graph_objs as go
import time
import pandas as pd
import datetime
from datetime import timedelta

class DataCollector:
    """
    Liest regelmäßig Daten von BaseCar und zeigt sie live in Dash an.
    self.latest_values enthält die aktuelle Messliste:
    [timestamp, sensor1, sensor2, sensor3]
    """

    def __init__(self, car, interval=0.5, max_points=100):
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
            html.H1('Raspberry PI Car - Live Data'),
            #dcc.Graph(id='live-graph', style={'margin-top': '0px'}),   
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.H5("Messwerte auswählen"),
                        dcc.RadioItems(
                            id='graph-selector',
                            options=[
                                {'label': 'Alle', 'value': 'all'},
                                {'label': 'Speed', 'value': 'speed'},
                                {'label': 'Steering', 'value': 'steering'},
                                {'label': 'Direction', 'value': 'direction'}
                            ],
                            value='all',
                            style={'display': 'block', 'margin-top': '10px'}
                        )
                    ], style={'padding': '10px', 'border': '1px solid #ccc', 'border-radius': '5px'})
                ], width=2, style={'margin-top': '100px'}),  # Linke Spalte für Radio Buttons

                dbc.Col([
                    dcc.Graph(id='live-graph', style={'margin-top': '0px'})
                ], width=10)  # Rechte Spalte für den Graphen
            ]),      

            dbc.Row([
                dbc.Col([
                    daq.Knob(id='steering-bar', label="Lenkwinkel", max=180, value=90, size=200,
                        scale={'start': 0, 'labelInterval': 30, 'interval': 30}
                    ),
                ], width=4),

                dbc.Col([
                    daq.Gauge(id='speed-gauge', label="Geschwindigkeit", min=0, max=100, value=0, size=200)
                ], width=4),

                dbc.Col([
                    daq.LEDDisplay(id='direction-led', label="Richtung", value="---", size=50)
                ], width=4)
            ],style={'margin-bottom': '0px'}),

            html.Div(id='driving_stats', style={'margin-top': '20px', 'font-weight': 'bold'}),
            dcc.Interval(id='interval-component', interval=int(self.interval * 1000), n_intervals=0)
        ])
            

        self.app.callback(
            Output('live-graph', 'figure'),
            Output('speed-gauge', 'value'),
            Output('steering-bar', 'value'),
            Output('direction-led', 'value'),
            Input('interval-component', 'n_intervals'),
            Input('graph-selector', 'value')
        )(self.update_graph)

        self.app.callback(
        Output('driving_stats', 'children'),
        Input('interval-component', 'n_intervals')
        )(self.update_driving_stats)

    def update_graph(self, n, selected):
        # Erzeugt die Plotly-Grafik aus den gespeicherten Daten
        fig = go.Figure()
        if selected == 'all' or selected == 'speed':
            fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor1),
                                    mode='lines', name='Speed'))
        if selected == 'all' or selected == 'steering':
            fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor2),
                                    mode='lines', name='Steering'))
        if selected == 'all' or selected == 'direction':
            fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor3),
                                    mode='lines', name='Direction'))

        # fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor1), mode='lines+markers', name='Speed'))
        # fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor2), mode='lines+markers', name='Steering'))
        # fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor3), mode='lines+markers', name='Direction'))

        #fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor1), mode='lines', name='Speed'))
        #fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor2), mode='lines', name='Steering'))
        #fig.add_trace(go.Scatter(x=list(self.timestamps), y=list(self.sensor3), mode='lines', name='Direction'))

        #fig.update_layout(title='Live Vehicle Data', xaxis_title='Time', yaxis_title='Values')

        # Feste Achsenbereiche definieren
        fig.update_layout(
            #title='Live Vehicle Data',
            xaxis_title='Zeit',
            yaxis_title='Messwerte',
            yaxis=dict(range=[-50, 140], fixedrange=True),    # Y-Achse fix
            showlegend=True
        )

        gauge_value = int(self.sensor1[-1]) if self.sensor1 else 0
        steering_value = int(self.sensor2[-1]) if self.sensor2 else 0
        direction_value = str(self.sensor3[-1]) if self.sensor3 else "--"

        return fig, gauge_value, steering_value, direction_value


    def update_driving_stats(self,n):
        try:
            # Konvertiere alle Spalten in numerisch
            df_numeric = self.car.driving_dataframe.apply(pd.to_numeric, errors='coerce')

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
            stats = stats.round(2)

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

    def run(self):
        """Endlosschleife: collect_data() """

        while True:
            latest_measure = self.car.collect_data()  # Holt die aktuelle Messung direkt
            # Erwartet: [timestamp, speed, steering_angle, direction]

            if latest_measure.any():
                self.timestamps.append(latest_measure[0])
                self.sensor1.append(latest_measure[1])
                self.sensor2.append(latest_measure[2])
                self.sensor3.append(latest_measure[3])

            time.sleep(self.interval)
