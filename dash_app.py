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
