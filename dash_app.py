import dash
import plotly.graph_objs as go
import pandas as pd
import plotly.express as px
import time

from dash import Dash, dcc, html, Input, Output, State
from dash.dependencies import Input, Output
import src.basecar as bc
import dash_bootstrap_components as dbc

df = pd.read_csv('Mode_1.csv')

# Dash App erstellen
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

fig = go.Figure(
    data=[
         go.Scatter(x=df["timestamp"], y=df["speed"], mode='lines+markers'
         )
    ],
    layout=go.Layout(title='Speed über Zeit')
)

app.layout = html.Div(
     [dbc.Row([html.H1('Fahren mit dem Raspberry PI')]),
     dbc.Row([html.P("Erste Messung")]),
     dbc.Row([dcc.Graph(id='plot_speed', figure=fig)]),
     dbc.Row([html.P('Wählen Sie einen Mode')]),
     dbc.Row([dcc.Dropdown(id='mode', options=['mode1', 'mode2', 'mode3', 'mode4'], value=[1,2,3,4], placeholder='Mode auswählen')]),
     dbc.Row([dbc.Col(html.Button('Start', id="start_button", n_clicks=0)), dbc.Col(html.Button('Stop', id='stop_button', n_clicks=0)), dbc.Col(html.Button('Speichern', id='save_button', n_clicks=0))]),
     dbc.Row([html.P('Anleitung')]),
     dbc.Row([html.Span("""
    1. Wählen Sie den Mode.
    2. Drücken Sie Start.
    3. Warten Sie auf die Ausgabe.
    4. Speichern Sie die Ergebnisse in einer csv-Datei""", style={"whiteSpace": "pre-line"})])
     ]
    #dcc.Slider(min=0, max=10),
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8051, debug=True)


@app.callback(
     #Output('graph', 'figure'),
     Input('mode', 'value'),
     Input("start_button", "n_clicks"),
     Input("save_button", "n_clicks"),
     Input("stop_button", "n_clicks")  
 )

def update_graph():
     pass
    #return fig
    return px.line(df, x='timestamp', y=value)

def change_greeting(in1, in2):
     return f"{in1} du!"

def button_geklickt(n_clicks):
     if n_clicks > 0:
         return f"Button wurde {n_clicks} Mal gedrückt!"
     return "Noch nicht gedrückt."   

# # Funktion zum Starten der App
# def run_dash():
#     app.run_server(debug=False, use_reloader=False)  # reloader=False, wenn Threading verwendet wird


