import dash
import plotly.graph_objs as go
import pandas as pd
import dash_bootstrap_components as dbc
import threading

from dash import Dash, dcc, html, Input, Output, State
from src.soniccar import SonicCar

df = pd.read_csv('Mode_4.csv')
sonic_car = SonicCar()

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
    data=[go.Scatter(x=df["timestamp"], y=df["speed"], mode='lines+markers')],
    layout=go.Layout(title='Speed über Zeit')
)

app.layout = html.Div([
    dbc.Row([html.H1('Fahren mit dem Raspberry PI')]),
    dbc.Row([dcc.Graph(id='plot_speed', figure=fig)]),

    dbc.Row([html.P('Wählen Sie einen Mode')]),
    dbc.Row([
        dcc.Dropdown(
            id='mode',
            options=[
                {'label': 'Mode 1', 'value': 'mode1'},
                {'label': 'Mode 2', 'value': 'mode2'},
                {'label': 'Mode 3', 'value': 'mode3'},
                {'label': 'Mode 4', 'value': 'mode4'}
            ],
            placeholder='Mode auswählen'
        )
    ]),

    dbc.Row([
        dbc.Col(html.Button('Start', id="start_button", n_clicks=0)),
        dbc.Col(html.Button('Stop', id='stop_button', n_clicks=0)),
        dbc.Col(html.Button('Speichern', id='save_button', n_clicks=0))
    ]),

    dbc.Row([html.Div(id="status")])
])

def run_mode(mode):
    """In einem separaten Thread ausführen."""
    if mode == 'mode1':
        sonic_car.drive_mode_1()
    elif mode == 'mode2':
        sonic_car.drive_mode_2()
    elif mode == 'mode3':
        sonic_car.drive_mode_3(10)
    elif mode == 'mode4':
        sonic_car.drive_mode_4(10)

@app.callback(
    Output("status", "children"),
    Output("start_button", "disabled"),
    Input("start_button", "n_clicks"),
    State("mode", "value")
)
def start_drive(n_clicks, mode):
    if n_clicks > 0:
        if mode is None:
            return "Bitte zuerst einen Mode auswählen!", False

        # Starte Fahrmodus im Hintergrund
        threading.Thread(target=run_mode, args=(mode,), daemon=True).start()
        return f"Starte {mode}...", True

    return "Bereit.", False


@app.callback(
    Output("stop_button", "disabled"),
    Input("stop_button", "n_clicks")
)
def stop_car(n_clicks):
    if n_clicks > 0:
        sonic_car.stop()
        return True
    return False


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8051, debug=True)
