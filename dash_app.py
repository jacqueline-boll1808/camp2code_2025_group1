"""
    Information: main programm for dash app project phase 1
    File name: dash_app.py
    Author: Christian Bauer, Jacqueline Boll, Patrick Nardone, Michael Dornseifer
    Date created: 2025-11-13
    Date last modified: 2025-11-21
    Python Version: 3.7
    Usage: call python3 dash_app.py
"""
import dash
import plotly.graph_objs as go
import pandas as pd
import dash_bootstrap_components as dbc
import threading
import time
from datetime import datetime
from dash import Dash, dcc, html, Input, Output, State
import numpy as np
from src.sensorcar import SensorCar
import json
import numpy as np
import os

# Globale Variablen für Kalibrierung
calibration_step = 0
background_ref = None
line_ref = None
needs_calibration = True

# Globale Zustände
running = False
current_mode = None
drive_finished_message = "" 
input_distance = 20 # default threshold distance for ultrasonic sensors
df = None
df_live = None
# Get path of dash app to load json
dirpath = os.path.dirname(os.path.abspath(__file__))
path = dirpath+"/helpers/config.json"

try:
    with open(path, "r") as f:
        data = json.load(f)
        turning_offset = data["turning_offset"]
        forward_A = data["forward_A"]
        forward_B = data["forward_B"]
        calibrated_references = data["calibrated_references"]
        background_threshold = data["background_threshold"]
        steering_multiplier = data["steering_multiplier"]
except:
    print("Keine geeignete Datei config.json gefunden, Verwendung von Default-Werten!")
    turning_offset = 0
    forward_A = 0
    forward_B = 0
    calibrated_references = [300, 300, 300, 300, 300]
    background_threshold = 0.9
    steering_multiplier = 1.3
else:
    print("config.json geladen...")



# Set up car and dash app
car = SensorCar(turning_offset, forward_A, forward_B, references_high = calibrated_references, background_threshold=background_threshold, steering_multiplier=steering_multiplier)
external_stylesheets = [dbc.themes.DARKLY]
app = dash.Dash(__name__, external_stylesheets = external_stylesheets)

# -----------------------------
# NAVIGATION BAR
# -----------------------------
navbar = dbc.NavbarSimple(
    brand="Camp2Code Gruppe 1",
    brand_href="#",
    color="primary",
    dark=True,
    children=[
        dbc.NavItem(dbc.NavLink("🏠", href="http://localhost:8050")),
        dbc.NavItem(dbc.NavLink("Projektphase 2", href="http://localhost:8052")),
        dbc.NavItem(dbc.NavLink("Kalibrierung Kamerafilter", href="http://localhost:8053")),
    ],
    className="mb-4"
)

# app.layout = html.Div([
#     navbar,
#     dbc.Row([html.H1('Fahren mit dem Raspberry PI')]),
#     dbc.Row([
#         dbc.Col(dcc.Input(id="csv_input", type="text", placeholder="Dateiname z.B. Mode_1.csv",
#             style={
#                 "height": "50px",     
#                 "fontSize": "18px",
#                 "padding": "10px",
#                 "borderRadius": "12px",
#                 "border": "1px solid #aaa",
#                 "width": "100%"         
#             }
#         )),

#         dbc.Col(
#             html.Button(
#                 html.Div(
#                     [
#                         html.Div(
#                             "⏳",  # Sanduhr-Symbol
#                             style={
#                                 "fontSize": "20px",
#                                 "marginRight": "10px"
#                             }
#                         ),
#                         html.Span("LADEN", style={"fontSize": "18px", "fontWeight": "bold"})
#                     ],
#                     style={"display": "flex", "alignItems": "center", "justifyContent": "center"}
#                 ),
#                 id="load_button",
#                 n_clicks=0,
#                 style={
#                     "display": "flex",
#                     "alignItems": "center",
#                     "justifyContent": "center",
#                     "width": "180px",
#                     "borderRadius": "12px",
#                     "padding": "10px",
#                     "cursor": "pointer"
#                 }
#             )
#         ),
#         dbc.Col(dcc.Dropdown(
#             id='data_drop',
#             placeholder='Angezgeigte Daten'
#         )),
#     ]),

#     dbc.Row([dcc.Graph(id='plot_csv')]),
#     dbc.Row([
#         dbc.Col([html.P('Speed-Max')]),
#         dbc.Col([html.P('Speed-Min')]),
#         dbc.Col([html.P('Average-Speed')]),
#         dbc.Col([html.P('Strecke')]),
#         dbc.Col([html.P('Fahrzeit')])
#     ]),
#     dbc.Row([
#         dbc.Col([html.Div(id='spd_max')]),
#         dbc.Col([html.Div(id='spd_min')]),
#         dbc.Col([html.Div(id='spd_aver')]),
#         dbc.Col([html.Div(id='way')]),
#         dbc.Col([html.Div(id='full_time')])
#     ]),   

    
#     dbc.Row([dcc.Graph(id='plot')]),
#     dbc.Row([
#         dbc.Col([html.P('Live Speed-Max')]),
#         dbc.Col([html.P('Live Speed-Min')]),
#         dbc.Col([html.P('Live Average-Speed')]),
#         dbc.Col([html.P('Live Strecke')]),
#         dbc.Col([html.P('Live Fahrzeit')])
#     ]),
#     dbc.Row([
#         dbc.Col([html.Div(id='live_spd_max')]),
#         dbc.Col([html.Div(id='live_spd_min')]),
#         dbc.Col([html.Div(id='live_spd_aver')]),
#         dbc.Col([html.Div(id='live_way')]),
#         dbc.Col([html.Div(id='live_full_time')])
#     ]),   

#         dbc.Row([
#         dbc.Col([html.P('Wählen Sie einen Mode')]),
#         dbc.Col([html.P('Geben Sie für Fahrmodi 3, 4 und 7 eine Distanz ein')]),
#         dbc.Col([html.P('Kalibrierbutton und Kalibrierfortschritt')])  
#     ]),

#     dbc.Row([
#         dbc.Col(dcc.Dropdown(
#             id='mode',
#             options=[{'label': f'Mode {i}', 'value': f'mode{i}'} for i in range(1, 8)],
#             placeholder='Mode auswählen'
#         )),
#         dbc.Col(dcc.Input(id="input_distance", type="number", placeholder="Distanz [cm]")),
#         dbc.Col(dbc.Progress(id="calib_progress", value=0, striped=True, animated=True,
#             style={
#                 "width": "60%",           
#                 "borderRadius": "12px",
#             })) 
#     ]),

#     dbc.Row([
#         # START Button
#         dbc.Col(
#             html.Button(
#                 html.Div(
#                     [
#                         html.Div(
#                             "",
#                             style={
#                                 "width": "22px",
#                                 "height": "22px",
#                                 "borderRadius": "50%",
#                                 "backgroundColor": "green",
#                                 "marginRight": "10px"
#                             }
#                         ),
#                         html.Span("START", style={"fontSize": "18px", "fontWeight": "bold"})
#                     ],
#                     style={"display": "flex", "alignItems": "center", "justifyContent": "center"}
#                 ),
#                 id="start_button",
#                 n_clicks=0,
#                 style={
#                     "width": "180px",
#                     "borderRadius": "12px",
#                     "padding": "10px",
#                     "cursor": "pointer"
#                 }
#             )
#         ),

#         # STOP Button
#         dbc.Col(
#             html.Button(
#                 [
#                     html.Div(
#                         "",
#                         style={
#                             "width": "22px",
#                             "height": "22px",
#                             "borderRadius": "50%",
#                             "backgroundColor": "red",
#                             "marginRight": "10px"
#                         }
#                     ),
#                     html.Span("STOP", style={"fontSize": "18px", "fontWeight": "bold"})
#                 ],
#                 id="stop_button",
#                 style={
#                     "display": "flex",
#                     "alignItems": "center",
#                     "justifyContent": "center",
#                     "width": "180px",
#                     "borderRadius": "12px",
#                     "padding": "10px",
#                     "cursor": "pointer"
#                 }
#             )
#         ),

        
#         dbc.Col(
#         html.Button(
#             html.Div(
#                 [
#                     html.Div("⚙️", style={
#                         "fontSize": "20px",
#                         "marginRight": "10px"
#                     }),
#                     html.Span(id="calib_button_text", children="KALIBRIEREN", 
#                             style={"fontSize": "18px", "fontWeight": "bold"})
#                 ],
#                 style={"display": "flex", "alignItems": "center", "justifyContent": "center"}
#             ),
#             id="calibrate_button",
#             n_clicks=0,
#             style={
#                 "display": "flex",
#                 "alignItems": "center",
#                 "justifyContent": "center",
#                 "width": "280px",
#                 "borderRadius": "12px",
#                 "padding": "10px",
#                 "cursor": "pointer"
#                 }
#             )
#         )


#     ]),
#     dbc.Row([
#         dbc.Col(dcc.Input(id="csv_save", type="text", placeholder="Dateiname z.B. Mode_1.csv",
#             style={
#                 "height": "50px",     
#                 "fontSize": "18px",
#                 "padding": "10px",
#                 "borderRadius": "12px",
#                 "border": "1px solid #aaa",
#                 "width": "100%"         
#             }
#         )),
#         dbc.Col(
#             html.Button(
#                 html.Div(
#                     [
#                         html.Div(
#                             "💾",  # Disketten-Symbol
#                             style={
#                                 "fontSize": "20px",
#                                 "marginRight": "10px"
#                             }
#                         ),
#                         html.Span("SPEICHERN", style={"fontSize": "18px", "fontWeight": "bold"})
#                     ],
#                     style={"display": "flex", "alignItems": "center", "justifyContent": "center"}
#                 ),
#                 id="save_button",
#                 n_clicks=0,
#                 style={
#                     "display": "flex",
#                     "alignItems": "center",
#                     "justifyContent": "center",
#                     "width": "200px",
#                     "borderRadius": "12px",
#                     "padding": "10px",
#                     "cursor": "pointer",
#                 }
#             )
#         )
#     ]),
#     dbc.Row([html.Div(id="status", style={"marginTop": "15px", "fontWeight": "bold"})]),
#     dbc.Row([dcc.Interval(id="interval-update", interval=500, n_intervals=0)])
# ])
app.layout = dbc.Container(
    [
        navbar,

        dbc.Card(
            [
                dbc.CardHeader(html.H4("Fahren mit dem Raspberry Pi")),
                dbc.CardBody(
                    [
                        # ---------------- CSV Laden ----------------
                        html.H5("CSV-Datei laden"),
                        dbc.Row(
                            [
                                dbc.Col(
                                    dcc.Input(
                                        id="csv_input",
                                        type="text",
                                        placeholder="Dateiname z.B. Mode_1.csv",
                                        style={
                                            "height": "50px",
                                            "fontSize": "18px",
                                            "padding": "10px",
                                            "borderRadius": "12px",
                                            "border": "1px solid #aaa",
                                            "width": "100%"
                                        }
                                    ),
                                    md=6
                                ),
                                dbc.Col(
                                    html.Button(
                                        html.Div(
                                            [
                                                html.Div("⏳", style={"fontSize": "20px", "marginRight": "10px"}),
                                                html.Span("LADEN", style={"fontSize": "18px", "fontWeight": "bold"})
                                            ],
                                            style={"display": "flex", "alignItems": "center", "justifyContent": "center"}
                                        ),
                                        id="load_button",
                                        n_clicks=0,
                                        style={
                                            "width": "180px",
                                            "borderRadius": "12px",
                                            "padding": "10px",
                                            "cursor": "pointer"
                                        }
                                    ),
                                    md=3
                                ),
                                dbc.Col(
                                    dcc.Dropdown(id="data_drop", placeholder="Angezeigte Daten"),
                                    md=3
                                )
                            ],
                            className="mb-4"
                        ),

                        dcc.Graph(id="plot_csv", className="mb-4"),

                        # ---------------- CSV Stats ----------------
                        html.H5("CSV-Statistiken"),
                        dbc.Row(
                            [
                                dbc.Col(html.P("Speed-Max")),
                                dbc.Col(html.P("Speed-Min")),
                                dbc.Col(html.P("Average-Speed")),
                                dbc.Col(html.P("Strecke")),
                                dbc.Col(html.P("Fahrzeit"))
                            ]
                        ),
                        dbc.Row(
                            [
                                dbc.Col(html.Div(id="spd_max")),
                                dbc.Col(html.Div(id="spd_min")),
                                dbc.Col(html.Div(id="spd_aver")),
                                dbc.Col(html.Div(id="way")),
                                dbc.Col(html.Div(id="full_time"))
                            ],
                            className="mb-4"
                        ),

                        # ---------------- Live Plot ----------------
                        html.H5("Live-Daten"),
                        dcc.Graph(id="plot", className="mb-4"),

                        dbc.Row(
                            [
                                dbc.Col(html.P("Live Speed-Max")),
                                dbc.Col(html.P("Live Speed-Min")),
                                dbc.Col(html.P("Live Average-Speed")),
                                dbc.Col(html.P("Live Strecke")),
                                dbc.Col(html.P("Live Fahrzeit"))
                            ]
                        ),
                        dbc.Row(
                            [
                                dbc.Col(html.Div(id="live_spd_max")),
                                dbc.Col(html.Div(id="live_spd_min")),
                                dbc.Col(html.Div(id="live_spd_aver")),
                                dbc.Col(html.Div(id="live_way")),
                                dbc.Col(html.Div(id="live_full_time"))
                            ],
                            className="mb-4"
                        ),

                        # ---------------- Mode Auswahl ----------------
                        html.H5("Fahrmodus auswählen"),
                        dbc.Row(
                            [
                                dbc.Col(
                                    dcc.Dropdown(
                                        id="mode",
                                        options=[{"label": f"Mode {i}", "value": f"mode{i}"} for i in range(1, 8)],
                                        placeholder="Mode auswählen"
                                    ),
                                    md=4
                                ),
                                dbc.Col(
                                    dcc.Input(id="input_distance", type="number", placeholder="Distanz [cm]"),
                                    md=4
                                ),
                                dbc.Col(
                                    dbc.Progress(
                                        id="calib_progress",
                                        value=0,
                                        striped=True,
                                        animated=True,
                                        style={"width": "100%", "borderRadius": "12px"}
                                    ),
                                    md=4
                                )
                            ],
                            className="mb-4"
                        ),

                        # ---------------- Buttons ----------------
                        html.H5("Steuerung"),
                        dbc.Row(
                            [
                                dbc.Col(
                                    html.Button(
                                        html.Div(
                                            [
                                                html.Div(
                                                    "",
                                                    style={
                                                        "width": "22px",
                                                        "height": "22px",
                                                        "borderRadius": "50%",
                                                        "backgroundColor": "green",
                                                        "marginRight": "10px"
                                                    }
                                                ),
                                                html.Span("START", style={"fontSize": "18px", "fontWeight": "bold"})
                                            ],
                                            style={"display": "flex", "alignItems": "center", "justifyContent": "center"}
                                        ),
                                        id="start_button",
                                        n_clicks=0,
                                        style={
                                            "width": "180px",
                                            "borderRadius": "12px",
                                            "padding": "10px",
                                            "cursor": "pointer"
                                        }
                                    ),
                                    md=4
                                ),

                                dbc.Col(
                                    html.Button(
                                        [
                                            html.Div(
                                                "",
                                                style={
                                                    "width": "22px",
                                                    "height": "22px",
                                                    "borderRadius": "50%",
                                                    "backgroundColor": "red",
                                                    "marginRight": "10px"
                                                }
                                            ),
                                            html.Span("STOP", style={"fontSize": "18px", "fontWeight": "bold"})
                                        ],
                                        id="stop_button",
                                        style={
                                            "display": "flex",
                                            "alignItems": "center",
                                            "justifyContent": "center",
                                            "width": "180px",
                                            "borderRadius": "12px",
                                            "padding": "10px",
                                            "cursor": "pointer"
                                        }
                                    ),
                                    md=4
                                ),

                                dbc.Col(
                                    html.Button(
                                        html.Div(
                                            [
                                                html.Div("⚙️", style={"fontSize": "20px", "marginRight": "10px"}),
                                                html.Span(
                                                    id="calib_button_text",
                                                    children="KALIBRIEREN",
                                                    style={"fontSize": "18px", "fontWeight": "bold"}
                                                )
                                            ],
                                            style={"display": "flex", "alignItems": "center", "justifyContent": "center"}
                                        ),
                                        id="calibrate_button",
                                        n_clicks=0,
                                        style={
                                            "width": "280px",
                                            "borderRadius": "12px",
                                            "padding": "10px",
                                            "cursor": "pointer"
                                        }
                                    ),
                                    md=4
                                )
                            ],
                            className="mb-4"
                        ),

                        # ---------------- CSV Speichern ----------------
                        html.H5("CSV speichern"),
                        dbc.Row(
                            [
                                dbc.Col(
                                    dcc.Input(
                                        id="csv_save",
                                        type="text",
                                        placeholder="Dateiname z.B. Mode_1.csv",
                                        style={
                                            "height": "50px",
                                            "fontSize": "18px",
                                            "padding": "10px",
                                            "borderRadius": "12px",
                                            "border": "1px solid #aaa",
                                            "width": "100%"
                                        }
                                    ),
                                    md=6
                                ),
                                dbc.Col(
                                    html.Button(
                                        html.Div(
                                            [
                                                html.Div("💾", style={"fontSize": "20px", "marginRight": "10px"}),
                                                html.Span("SPEICHERN", style={"fontSize": "18px", "fontWeight": "bold"})
                                            ],
                                            style={"display": "flex", "alignItems": "center", "justifyContent": "center"}
                                        ),
                                        id="save_button",
                                        n_clicks=0,
                                        style={
                                            "width": "200px",
                                            "borderRadius": "12px",
                                            "padding": "10px",
                                            "cursor": "pointer"
                                        }
                                    ),
                                    md=3
                                )
                            ],
                            className="mb-4"
                        ),

                        html.Div(id="status", style={"marginTop": "15px", "fontWeight": "bold"}),
                        dcc.Interval(id="interval-update", interval=500, n_intervals=0)
                    ]
                )
            ],
            className="mb-4"
        )
    ],
    fluid=True
)


def drive_thread_loop() -> None:
    """
    Thread for starting drive modes 
    """
    global running, current_mode, drive_finished_message, input_distance

    while True:
        if running and current_mode:
            # Drive-Mode starten
            if current_mode == 'mode1': car.drive_mode_1()
            elif current_mode == 'mode2': car.drive_mode_2()
            elif current_mode == 'mode3': car.drive_mode_3(min_distance=input_distance)
            elif current_mode == 'mode4': car.drive_mode_4(min_distance=input_distance)
            elif current_mode == 'mode5': car.drive_mode_5(turn = False)
            elif current_mode == 'mode6': car.drive_mode_6()
            elif current_mode == 'mode7': car.drive_mode_7(min_distance=input_distance)

            # ---- AUTOMATISCHES ENDE NACH KOMPLETTEM DURCHLAUF ----
            drive_finished_message = f"{current_mode} beendet."

            running = False
            current_mode = None

        time.sleep(0.1)


# -------------------------------------------
# LIVE-PLOT
# -------------------------------------------
@app.callback(Output("plot", "figure"), 
              Input("interval-update", "n_intervals"))

def update_live_graph(n) -> go.Figure:
    """
    Updates figure with live driving data

    Args:
        n (_UNDEFINED): Update Interval

    Returns:
        go.Figure: Plot with live driving data from dataframe
    """
    global df_live 

    df_live = car.driving_dataframe
    fig = go.Figure()
    if not df_live.empty:
        for col in df_live.columns:
            template = f"<b>{col}: %{{y}}</b><br>%{{x|%Y/%m/%d<br>%H:%M:%S.%L}}"
            if col != "timestamp":
                fig.add_trace(go.Scatter(
                    x=pd.to_datetime(df_live["timestamp"]),
                    y=df_live[col],
                    mode="lines+markers",
                    name=col,
                    hovertemplate=template
                ))
    fig.update_layout(title="Live-Daten", xaxis_title="Zeit")
    return fig


# -------------------------------------------
# DISPLAY LIVE STATS
# -------------------------------------------
@app.callback(
    Output("live_spd_max", "children"),
    Output("live_spd_min", "children"),
    Output("live_spd_aver", "children"),
    Output("live_way", "children"),
    Output("live_full_time", "children"),
    Input("interval-update", "n_intervals")
)

def update_stats(n) -> tuple:
    """
    Updates the Live Stats according to live driving data. Returns "-","-","-","-","-" if no live data is available

    Args:
        n (_UNDEFINED): Update Interval

    Returns:
        tuple: tuple with max speed, min speed, mean speed, distance traveled and time traveled
    """
    df_live = car.driving_dataframe
    if df_live.empty:
        # Always return 5 values
        return "-", "-", "-", "-", "-"

    live_spd_max = df_live["speed"].max()
    live_spd_min = df_live["speed"].min()
    live_spd_aver = round(df_live["speed"].mean(), 2)

    df_sorted = df_live.sort_values("timestamp")
    live_way = 0
    live_full_time = 0
    if len(df_sorted) > 1:
        times = pd.to_datetime(df_sorted["timestamp"])
        diffs = (times.diff().dt.total_seconds().fillna(0))
        diffs = pd.concat([diffs.iloc[1:], diffs.iloc[:1]]).reset_index(drop=True)
        live_way = (df_sorted["speed"].abs() * diffs).sum()
        live_full_time = (times.iloc[-1] - times.iloc[0]).total_seconds()

    return (
        f"{live_spd_max} cm/s",
        f"{live_spd_min} cm/s",
        f"{live_spd_aver} cm/s",
        f"{int(live_way)} cm",
        f"{int(live_full_time)} s"
    )


# -------------------------------------------
# LOAD CSV
# -------------------------------------------
@app.callback(Output("plot_csv", "figure", allow_duplicate=True), Output("data_drop", "options"), Input("load_button", "n_clicks"),
              State("csv_input", "value"), prevent_initial_call=True)
def load_csv(n: int, filename: str) -> go.Figure:
    """
    Loads csv and returns go.Figure with csv data. 

    Args:
        n (int): number of clicks on load button
        filename (str): filename of csv file to load

    Returns:
        go.Figure: figure which displays data from csv file
    """
    global df

    if not filename:
        return go.Figure(layout=go.Layout(title="Bitte Dateiname eingeben")), []
    
    try:
        df = pd.read_csv(filename)
        fig = go.Figure()     
        for col in df.columns:
            template = f"<b>{col}: %{{y}}</b><br>%{{x|%Y/%m/%d%H:%M:%S.%L}}"
            if col != "timestamp":
                fig.add_trace(go.Scatter(
                    x=pd.to_datetime(df["timestamp"]),
                    y=df[col],
                    mode="lines+markers",
                    name=col,
                    hovertemplate=template
                ))
                
        fig.update_layout(title=f"Daten aus {filename}", xaxis_title="Zeit")

        options = [
            {"label": col, "value": col}
            for col in df.columns
            if col != "timestamp"
        ]
        
        return fig, options
    
    except Exception as e:
        return go.Figure(layout=go.Layout(title=f"Fehler: {e}")), []


# -------------------------------------------
# Select Data CSV
# -------------------------------------------

@app.callback(Output("plot_csv", "figure"), Input("data_drop", "value"),
               prevent_initial_call=True)
def show_csv_value(selected: str) -> go.Figure:
    """
    Callback to show only data series selected in dropdown from Dataframe

    Args:
        selected (str): selected data series in dropdown

    Returns:
        go.Figure: Updated figure
    """
    global df
    fig = go.Figure()  
    template = f"<b>{selected}: %{{y}}</b><br>%{{x|%Y/%m/%d%H:%M:%S.%L}}"
    fig.add_trace(go.Scatter(
                    x=pd.to_datetime(df["timestamp"]),
                    y=df[selected],
                    mode='lines+markers',
                    name= selected,
                    hovertemplate = template
                ))
    return fig


# -------------------------------------------
# STATS FOR CSV FILE
# -------------------------------------------
@app.callback(
    Output("spd_max", "children", allow_duplicate=True),
    Output("spd_min", "children", allow_duplicate=True),
    Output("spd_aver", "children", allow_duplicate=True),
    Output("way", "children", allow_duplicate=True),
    Output("full_time", "children", allow_duplicate=True),
    Input("load_button", "n_clicks"),
    State("csv_input", "value"),
    prevent_initial_call=True
)
def update_csv_stats(n: int, filename: str) -> tuple:
    """
    Updates the Stats according to driving data of csv file. Returns "-","-","-","-","-" if no data is available


    Args:
        n (int): number of clicks on load button
        filename (str): filename of csv file to load

    Returns:
        tuple (int, int, float, int, int): tuple with max speed, min speed, mean speed, distance traveled and time traveled
    """
    if not filename:
        return "-", "-", "-", "-", "-"
    try:
        df = pd.read_csv(filename)
        if df.empty:
            return "-", "-", "-", "-", "-"

        spd_max = df["speed"].max()
        spd_min = df["speed"].min()
        spd_aver = round(df["speed"].mean(), 2)

        df_sorted = df.sort_values("timestamp")
        way = 0
        full_time = 0
        if len(df_sorted) > 1:
            times = pd.to_datetime(df_sorted["timestamp"])
            diffs = times.diff().dt.total_seconds().fillna(0)
            diffs = pd.concat([diffs.iloc[1:], diffs.iloc[:1]]).reset_index(drop=True)
            ## Alternativ ##
            # for i in df.index:
            #     if i + 1 < len(df):
            #      way = way + diffs[i+1] * abs(df.loc[i, 'speed']) 
            way = (df_sorted["speed"].abs() * diffs).sum()
            full_time = (times.iloc[-1] - times.iloc[0]).total_seconds()

        return (
            f"{spd_max} cm/s",
            f"{spd_min} cm/s",
            f"{spd_aver} cm/s",
            f"{int(way)} cm",
            f"{int(full_time)} s"
        )
    except Exception as e:
        return f"Fehler: {e}", "-", "-", "-", "-"

# -------------------------------------------
# START BUTTON
# -------------------------------------------
@app.callback(Output("status", "children"), Input("start_button", "n_clicks"),
              State("mode", "value"), State("input_distance", "value"))
def start_drive(n: int, mode: str, min_dist: int) -> str:
    """
    Function to start drive mode. Returns status as String. 

    Args:
        n (int): number of clicks on start button
        mode (str): mode selected
        min_dist (int): allowed minimum distance measured by ultrasonic sensor while driving

    Returns:
        str: String to be printed to status. 
    """
    global running, current_mode, input_distance
    if n > 0:
        if not mode:
            return "Bitte Mode wählen!"
        if running:
            return "Fahrt läuft bereits!"
    
        # Prüfen, ob Mode 5, 6, 7 und Kalibrierung erforderlich
        if mode in ['mode5', 'mode6', 'mode7'] and car.has_default_references():
            current_mode = mode
            return "Kalibrierung erforderlich! Bitte über Kalibrier-Button durchführen."
        
        # Normales Starten
        current_mode = mode
        running = True
        input_distance = min_dist if min_dist is not None else 20
        return f"Starte {mode}..."
    return "Bereit."


# -------------------------------------------
# STOP BUTTON
# -------------------------------------------
@app.callback(Output("status", "children", allow_duplicate=True),
              Input("stop_button", "n_clicks"), prevent_initial_call=True)
def stop_car(n: int)-> str:
    """
    Function to stop drive mode if stop-Button is clicked. Updates the status. 

    Args:
        n (int): number of clicks on stop button

    Returns:
        str: String to be printed to status
    """
    global running
    if n > 0:
        running = False
        car.stop(True)
        return "Auto gestoppt."
    return "Bereit."


# -------------------------------------------
# CALIBRATE BUTTON AND CALIBRATE PROGRESS (Mode5/6/7)
# -------------------------------------------

@app.callback(
    Output("status", "children", allow_duplicate=True),
    Output("calib_button_text", "children"),
    Output("calib_progress", "value"),
    Input("calibrate_button", "n_clicks"),
    State("mode", "value"),
    prevent_initial_call=True
)
def calibrate_button_pressed(n_clicks: int, mode: str)->tuple:
    """
    Function to calibrate infrared button on click of calibrate button  (calibrate_button)

    Args:
        n_clicks (int): number of clicks on calibrate button
        mode (str): drive mode selected on dropdown

    Returns:
        tuple (str,str): Strings to be printed to status and calibrate button
    """
    global calibration_step, background_ref, line_ref, selected_mode_after_calibration, running, current_mode
    
    if mode != None:
        if calibration_step == 0:
            calibration_step = 1
            selected_mode_after_calibration = mode
            return (
                "Fahrzeug auf Boden stellen",
                "Boden messen",
                25
            )
        
        elif calibration_step == 1:
            background_ref = car._SensorCar__infrared.get_average(100)
            car.references_high = np.array(background_ref)
            calibration_step = 2
            return (
                f"Boden gemessen: {background_ref}. Auto auf schwarze Fläche stellen.",
                "Fläche messen",
                50
            )
        
        elif calibration_step == 2:
            line_ref = car._SensorCar__infrared.get_average(100)
            car.references_low = np.array(line_ref)
            if ((car.references_high - car.references_low) < 2).any():
                calibration_step = 0
                car.references_high = np.array([300,300,300,300,300])
                return (
                    f"Kalibrierung nicht erfolgreich, bitte wiederholen.",
                    f"KALIBRIEREN",
                    0
                )
            else:
                calibration_step = 3
                return (
                    f"Linie gemessen: {line_ref}.",
                    f"Starte {mode}.",
                    75
                )
        
        elif calibration_step == 3:
            calibration_step = 0
            running = True
            current_mode = selected_mode_after_calibration
            return (
                f"Kalibrierung abgeschlossen. Starte {current_mode}...",
                "Bereits kalibriert",
                100
            )
    else:
        return (
                f"Kein Mode gewählt. Kalibrierung in Mode 5/6/7 möglich.",
                "KALIBRIEREN",
                0
            )

# -------------------------------------------
# SAVE CSV
# -------------------------------------------
@app.callback(Output("status", "children", allow_duplicate=True),
              Input("save_button", "n_clicks"), State("csv_save", "value"),
              prevent_initial_call=True)
def save_data(n: int, filename: str) -> str:
    """
    Function to save driving data to csv file on click on save button. 

    Args:
        n (int): number of clicks on save button
        filename (str): filename to save csv file to

    Returns:
        str: String to be printed to status
    """
    if n > 0:
        if not filename:
            return "Bitte Dateiname eingeben!"
        try:
            car.export_log(filename)
            car.export_log(filename)
            return f"Daten in '{filename}' gespeichert."
        except Exception as e:
            return f"Fehler beim Speichern: {e}"
    return "Bereit."


# -------------------------------------------
# AUTOMATIC STATUS-UPDATE AFTER DRIVE END
# -------------------------------------------
@app.callback(
    Output("status", "children", allow_duplicate=True),
    Input("interval-update", "n_intervals"),
    prevent_initial_call=True
)
def check_drive_finished(_) -> str:
    """
    Updates status in regular intervals

    Raises:
        dash.exceptions.PreventUpdate: _description_

    Returns:
        str: String to be written to status
    """
    global drive_finished_message

    if drive_finished_message:
        msg = drive_finished_message
        drive_finished_message = ""  # zurücksetzen
        return msg

    raise dash.exceptions.PreventUpdate


# -------------------------------------------
# BUTTON TOGGLE
# -------------------------------------------
@app.callback(
    Output("start_button", "disabled", allow_duplicate=True),
    Output("stop_button", "disabled", allow_duplicate=True),
    Output("calibrate_button", "disabled", allow_duplicate=True),
    Input("status", "children"),
    Input("calib_progress", "value"),
    prevent_initial_call=True
)
def toggle_buttons(status: str, value: int) -> tuple:
    """
    Toggle disable of start and stop button depending status

    Args:
        status (str): String read from status

    Returns:
        tuple (bool, bool): Disabled bool for start and stop button 
    """
    if status is None:
        return False, True, False

    if "Starte" in status:
        return True, False, True  # Start disabled, Stop enabled, Cali disabled 
    if "gestoppt" in status:
        return False, True, False  # Start enabled, Stop disabled, Cali enabled 
    if "beendet" in status:
        return False, True, False  # Start enabled, Stop disabled, Cali enbled
    if value not in (0,100):
        return True, True, False  # Start disabled, Stop disabled, Cali enabled 

    return False, True, False


# -------------------------------------------
# MAIN
# -------------------------------------------
if __name__ == "__main__":
    threading.Thread(target=drive_thread_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=8051, debug=False)
