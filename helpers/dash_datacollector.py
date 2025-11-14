import time
from dash import Dash, dcc, html, Output, Input
import plotly.graph_objs as go
from collections import deque

class DataCollector:
    """
    Liest regelmäßig Daten von BaseCar und zeigt sie live in Dash an.
    self.latest_values enthält die aktuelle Messliste:
    [timestamp, sensor1, sensor2, sensor3]
    [datetime.now(), self.speed, self.steering_angle, self.direction] s. basecar.py get_log()
    """

    def __init__(self, car, interval=0.5, max_points=50):
        """
        :param car: Instanz von BaseCar
        :param interval: Abfrageintervall in Sekunden
        :param max_points: maximale Anzahl an Punkten im Graph
        """
        self.car = car
        self.interval = interval
        self.max_points = max_points
        self.legende_dash_plot = ["speed", "steering_angle", "direction"]
        self.car_type = ""

        # Speichern der letzten Messungen für die Graphen
        self.timestamps = deque(maxlen=max_points)
        self.sensor1 = deque(maxlen=max_points)
        self.sensor2 = deque(maxlen=max_points)
        self.sensor3 = deque(maxlen=max_points)

        # Dash-App vorbereiten
        self.app = Dash(__name__)
        self.app.layout = html.Div([
            html.H2("Live Vehicle Data"),
            dcc.Graph(id="live-graph"),
            dcc.Interval(
                id="interval-component",
                interval=int(self.interval * 1000),
                n_intervals=0
            )
        ])
        self.app.callback(
            Output("live-graph", "figure"),
            Input("interval-component", "n_intervals")
        )(self.update_graph)

    def run(self):
        """Endlosschleife: collect_data() alle interval Sekunden aufrufen."""
        print("[DataCollector] Starte Datensammlung …")
        try:
            while True:
                self.car.collect_data()
                latest = self.car.get_log()  # [timestamp, s1, s2, s3]
                #return [datetime.now(), self.speed, self.steering_angle, self.direction]  
                if latest and len(latest) == 4:
                    #self.car_type = "base_car"
                    ts, s1, s2, s3 = latest
                    self.timestamps.append(ts)
                    self.sensor1.append(s1)
                    self.sensor2.append(s2)
                    self.sensor3.append(s3)
                elif latest and len(latest) == 5:
                    #self.car_type = "sonic_car"
                    ts, s1, s2, s3, s4 = latest
                    self.timestamps.append(ts)
                    self.sensor1.append(s1)
                    self.sensor2.append(s2)
                    self.sensor3.append(s3)
                    self.sensor3.append(s4)

                time.sleep(self.interval)
        except KeyboardInterrupt:
            print("[DataCollector] Datensammlung gestoppt.")

    def update_graph(self, n_intervals):
        """Dash Callback: aktualisiert den Graphen mit aktuellen Werten."""

        #if self.car_type == "base_car":
        fig = go.Figure()
        if self.timestamps:
            fig.add_trace(go.Scatter(
                x=list(self.timestamps),
                y=list(self.sensor1),
                mode="lines+markers",
                name=self.legende_dash_plot[0]
            ))
            fig.add_trace(go.Scatter(
                x=list(self.timestamps),
                y=list(self.sensor2),
                mode="lines+markers",
                name=self.legende_dash_plot[1]
            ))
            fig.add_trace(go.Scatter(
                x=list(self.timestamps),
                y=list(self.sensor3),
                mode="lines+markers",
                name=self.legende_dash_plot[2]
            ))
        # else:
        #     print(f"Unbekannter Fahrzeugtyp: {self.car_type}")

        fig.update_layout(
            yaxis_title="Wert",
            xaxis_title="Zeit",
            title="Geschwindigkeit, Lenkwinkel und Richtung über Zeit",
            showlegend=True
        )
        return fig
