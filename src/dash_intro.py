from dash import Dash, html, dcc, Input, Output, State
import basecar as bc
import pandas as pd
import dash_bootstrap_components as dbc

df = pd.read_csv("fahrten.csv")

basecar = bc.BaseCar()

app = Dash(__name__,)

app.layout = html.Div([dbc.Row([html.H1("Dashboard", id="h-1")]),
                      dbc.Row([
                          #dbc.Col([dcc.Slider(min=0, max=10, step=1, id="slider-1")]),
                          dbc.Col(dcc.Dropdown(options=["Datenauswahl", "Modusauswahl"], value="Defaultwert", id="dd-1")),
                          dbc.Col(dcc.Dropdown(options=["v-max", "v-min", "v-average", "distance", "time"], value="Defaultwert", id="dd-2"))
                                ])
                        ])  

@app.callback(
    Output("dd-2", "options"),
    [Input("dd-1", "value")]             # in1

   # State("slider-1", "value")          # in2
)
def change_greeting(in1, in2):   # in1, in2, in3...
    return f"{in1} du! {in2}"

# @app.callback(
#     Output("h-1", "children", allow_duplicate=True),        # allow_.. erlaubt den Aufruf von gleichen Outputs in verschiedenen Funktionen
#     Input("dd-1", "value"),
#     prevent_initial_call=True
# )
# def change_name(in1):
#     df["Test"] = 1

#     df.to_csv("test.csv")
#     return f"{in1}"


if __name__ == "__main__":                                  # Debug = True --> Blauer Button wird angezeigt (Servererror, etc.) / 
    app.run(host="0.0.0.0", port=8050, debug=True)          # host="0.0.0.0", jedes Gerät aus WLAN hat zugriff, kann eingeschränkt werden auf IPs
                                                            