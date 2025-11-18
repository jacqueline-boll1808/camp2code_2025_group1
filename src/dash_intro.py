import dash
from dash import Dash, dcc, html, Input, Output
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from logger import CarLogger

# Logger initialisieren und KPIs berechnen
logger = CarLogger()
kpis = logger.analyze_all_sessions("fahrten.csv")

# CSV laden
df = pd.read_csv("fahrten.csv")
df["timestamp"] = pd.to_datetime(df["timestamp"])

# Relative Zeit pro Session berechnen
df["relative_time"] = df.groupby("session_id")["timestamp"].transform(
    lambda s: (s - s.min()).dt.total_seconds()
)

# Dash App
app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

app.layout = dbc.Container([
    html.H1("Fahrdaten Dashboard"),

    # KPI-Karten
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

# Callback: Diagramm aktualisieren je nach Dropdown-Auswahl
@app.callback(
    Output("data-graph", "figure"),
    Input("data-dropdown", "value")
)
def update_graph(selected_data):
    fig = px.line(
        df, x="relative_time", y=selected_data, color="session_id",
        title=f"{selected_data} pro Session"
    )
    return fig

if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=8050, debug=True)
