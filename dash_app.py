import dash
import plotly.graph_objs as go
import pandas as pd
import plotly.express as px
import time
import dash_bootstrap_components as dbc

from dash import Dash, dcc, html, Input, Output, State
from dash.dependencies import Input, Output
from src.basecar import BaseCar
from src.soniccar import SonicCar

df = pd.read_csv('Mode_4.csv')
sonic_car = SonicCar()
# Dash App erstellen
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

fig = go.Figure(
    data=
    [
        go.Scatter(
            x=df["timestamp"],
            y=df["speed"],
            mode='lines+markers',
            hovertemplate="Speed: %{y}<br>%{x|%Y/%m/%d<br>%H:%M:%S.%L}",
        )
    ],
    layout=go.Layout(title='Speed über Zeit')
)

app.layout = html.Div(
     [dbc.Row([html.H1('Fahren mit dem Raspberry PI')]),
     dbc.Row([html.P("Erste Messung")]),
     dbc.Row([dcc.Graph(id='plot_speed', figure=fig)]),
     dbc.Row([html.P('Wählen Sie einen Mode')]),
     dbc.Row([dcc.Dropdown(id='mode', options=['mode1', 'mode2', 'mode3', 'mode4'], placeholder='Mode auswählen')]),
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

@app.callback(
     Output('start_button', 'disabled'),
     Input('mode', 'value')
     #Input("start_button", "n_clicks"),
     #Input("save_button", "n_clicks"),
     #Input("stop_button", "n_clicks")  
 )

def start_drive_mode(value):
    if value == 'mode1':
        sonic_car.drive_mode_1()
        return
    elif value =='mode2':
        sonic_car.drive_mode_2()
        return
    elif value == 'mode3':
        sonic_car.drive_mode_3(10)
        return
    elif value == 'mode4':
        sonic_car.drive_mode_4(10)
    else:
        return
    #return fig
    #return px.line(df, x='timestamp', y=value)

# @app.callback(
#      Output('stop_button', 'disabled'),
#      Input("stop_button", "n_clicks")  
#  )

# def stop_drive(n_clicks):
#     if n_clicks >0:
#         sonic_car.stop()
#         return

def change_greeting(in1, in2):
     return f"{in1} du!"

def button_geklickt(n_clicks):
     if n_clicks > 0:
         return f"Button wurde {n_clicks} Mal gedrückt!"
     return "Noch nicht gedrückt."   

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8051, debug=True)




# # Funktion zum Starten der App
# def run_dash():
#     app.run_server(debug=False, use_reloader=False)  # reloader=False, wenn Threading verwendet wird


