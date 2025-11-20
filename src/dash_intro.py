# python3 -m src.dash_intro
"""
Dash Dashboard für Fahrdatenanalyse

Dieses Modul erstellt ein interaktives Dashboard mit Dash und Plotly,
um Fahrdaten aus CSV-Dateien zu visualisieren und wichtige Kennzahlen (KPIs)
darzustellen. Es dient als Auswertungstool für die Projektarbeit.

Funktionen:
    - Anzeige von KPIs (Geschwindigkeit, Strecke, Fahrzeit)
    - Interaktive Auswahl von Fahrdaten (Geschwindigkeit, Lenkwinkel, Richtung, Distanz)
    - Zeitliche Darstellung pro Session mit relativer Zeitachse
"""

import dash
from dash import Dash, dcc, html, Input, Output
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from src.logger import CarLogger
from src.sensorcar import SensorCar

# Fahrzeugobjekt
car = SensorCar()

# Logger initialisieren und KPIs berechnen
logger = CarLogger()
kpis = logger.analyze_all_sessions("fahrten.csv")

# CSV laden und vorbereiten
df = pd.read_csv("fahrten.csv")
df["timestamp"] = pd.to_datetime(df["timestamp"])

# Relative Zeit pro Session berechnen (Startzeit = 0 Sekunden)
df["relative_time"] = df.groupby("session_id")["timestamp"].transform(
    lambda s: (s - s.min()).dt.total_seconds()
)

# Dash App initialisieren mit Bootstrap-Theme
app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

# Layout der App
app.layout = dbc.Container([
    html.H1("Fahrdaten Dashboard"),

    # KPI-Karten (Kennzahlen)
    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader("Maximale Geschwindigkeit"),
            dbc.CardBody(html.H4(f"{kpis['v_max_gesamt']}"))
        ])),
        dbc.Col(dbc.Card([
            dbc.CardHeader("Minimale Geschwindigkeit"),
            dbc.CardBody(html.H4(f"{kpis['v_min_gesamt']}"))
        ])),
        dbc.Col(dbc.Card([
            dbc.CardHeader("Durchschnittsgeschwindigkeit"),
            dbc.CardBody(html.H4(f"{kpis['v_avg_gesamt']:.2f}"))
        ])),
    ]),
    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader("Gesamtstrecke"),
            dbc.CardBody(html.H4(f"{kpis['gesamt_strecke_m']:.2f} Meter"))
        ])),
        dbc.Col(dbc.Card([
            dbc.CardHeader("Gesamtfahrzeit"),
            dbc.CardBody(html.H4(f"{kpis['gesamt_fahrzeit']:.2f} Sekunden"))
        ])),
    ]),
    html.Hr(),
    
    # Menü für Fahrmodi
    html.H3("Fahrmodus starten"),
    dbc.Row([
        dbc.Col(dbc.Button("Fahrmodus 5", id="btn-5", color="primary")),
        dbc.Col(dbc.Button("Fahrmodus 6", id="btn-6", color="primary")),
        dbc.Col(dbc.Button("Fahrmodus 7", id="btn-7", color="primary")),
        dbc.Col(dbc.Button("Stop", id="btn-stop", color="secondary")),
    ]),
    html.Div(id="status-output", style={"margin Top": "20px"}),

    html.Hr(),

    # Dropdown für Fahrdaten-Auswahl
    html.Label("Fahrdaten auswählen:"),
    dcc.Dropdown(
        id="data-dropdown",
        options=[
            {"label": "Geschwindigkeit", "value": "speed"},
            {"label": "Lenkwinkel", "value": "steering_angle"},
            {"label": "Richtung", "value": "direction"},
            {"label": "Distanz", "value": "distance_m"},
        ],
        value="speed",  # Standardwert
        clearable=False
    ),

    # Graph für die gewählten Fahrdaten
    dcc.Graph(id="data-graph")
])

# Callback für Fahrmodi
@app.callback(
        Output("status-output", "children"),
        [Input("btn-5", "n_clicks"),
         Input("btn-6", "n_clicks"),
         Input("btn-7", "n_clicks"),
         Input("btn-stop", "n_clicks")]
)

def start_mode(btn5, btn6, btn7, btnstop):
    """
    Auswahl der Modi-Buttons 5-7 um in SensorCar Fahrmodi 5-7 zu starten

    Stop-Button beendet jeden SensorCar-Fahrmodus indem die Methode "self._stop_requested" in sensorcar aufruft

    """
    ctx = dash.callback_context
    if not ctx.triggered:
        return "Bitte einen Fahrmodus auswählen."
    button_id = ctx.triggered[0]["prop_id"].split(".")[0]

    car._stop_requested = False
    
    if button_id == "btn-5":
        car.Fahrmodus5(); return "Fahrmodus 5 gestartet."
    elif button_id == "btn-6":
        car.Fahrmodus6(); return "Fahrmodus 6 gestartet."
    elif button_id == "btn-7":
        car.Fahrmodus7(); return "Fahrmodus 7 gestartet."
    elif button_id == "btn-stop": 
        car._stop_requested = True;  
        


@app.callback(
    Output("data-graph", "figure"),
    Input("data-dropdown", "value")
)
def update_graph(selected_data: str):
    """
    Aktualisiert das Diagramm basierend auf der Auswahl im Dropdown-Menü.

    Args:
        selected_data (str): Spaltenname der Fahrdaten (z. B. "speed", "steering_angle").

    Returns:
        plotly.graph_objs.Figure: Liniendiagramm der gewählten Daten pro Session.
    """
    fig = px.line(
        df, x="relative_time", y=selected_data, color="session_id",
        title=f"{selected_data} pro Session"
    )
    return fig


if __name__ == "__main__":
    # Startet den Dash-Server auf Port 8050
    app.run_server(host="0.0.0.0", port=8050, debug=True)
