import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.graph_objs as go
import time
import pandas as pd

# Dash App erstellen
app = dash.Dash(__name__)

name=input('Geben Sie den Namen der CSV ein. ')
df=pd.read_csv(name)


fig = go.Figure()
fig.add_trace(go.Scatter(x=df['timestamp'], y=df['speed'], mode='lines+markers'))

app.layout = html.Div([
    html.H1("Daten von Hauptprogramm"),
    
    dcc.Graph(id='graph'),
    
    # # Interval für Updates
    # dcc.Interval(
    #     id='interval-component',
    #     interval=1000,  # 1 Sekunde
    #     n_intervals=0
    # )
])

@app.callback(
    Output('graph', 'figure'),
    Input('interval-component', 'n_intervals')
)
def update_graph():
    pass
    #return fig

# Funktion zum Starten der App
def run_dash():
    app.run_server(debug=False, use_reloader=False)  # reloader=False, wenn Threading verwendet wird

run_dash()

