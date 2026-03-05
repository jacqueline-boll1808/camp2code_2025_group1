import dash
from dash import html, dcc, Input, Output, State
import dash_bootstrap_components as dbc
import json
import os
import threading

from src.deepcar import DeepCar

# Globale Steuerungsvariablen
drive_thread = None

# Get path of dash app to load json
dirpath = os.path.dirname(os.path.abspath(__file__))
path = dirpath + "/helpers/config.json"
data = {}
try:
    with open(path, "r") as f:
        data = json.load(f)
        turning_offset = data["turning_offset"]
        forward_A = data["forward_A"]
        forward_B = data["forward_B"]   
        filter_h = data["filter_h"]
        filter_s = data["filter_s"]
        filter_v = data["filter_v"]
        thresh_line = data["thresh_line"]
        thresh_edge = data["thresh_edge"]
        max_line_gap = data["max_line_gap"]
        min_line = data["min_line"]
        crop_h = data["crop_h"]
        crop_w = data["crop_w"]
except:
    print("Keine geeignete Datei config.json gefunden, Verwendung von Default-Werten!")
    turning_offset = 0
    forward_A = 0
    forward_B = 0  
    filter_h = [0,180]
    filter_s = [0,255]
    filter_v = [0,255]
    thresh_line = 20
    thresh_edge = [0,255]
    max_line_gap = 10
    min_line = 20
    crop_h = [0,1]
    crop_w = [0,1]
else:
    print("config.json geladen...")

external_stylesheets = [dbc.themes.DARKLY]
app = dash.Dash(__name__, external_stylesheets=external_stylesheets)

deep_car = DeepCar(turning_offset, forward_A, forward_B, flag_calibrated=True,
                       filter_h = filter_h, filter_s=filter_s, filter_v=filter_v, crop_h = crop_h,
                       crop_w=crop_w, min_len_line=min_line, max_line_gap=max_line_gap, line_thresh=thresh_line, edge=thresh_edge)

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
        dbc.NavItem(dbc.NavLink("Projektphase 1", href="http://localhost:8051")),
        dbc.NavItem(dbc.NavLink("Kalibrierung Kamerafilter", href="http://localhost:8053")),
    ],
    className="mb-4"
)

# -----------------------------
# LAYOUT
# -----------------------------
app.layout = dbc.Container(
    [
        navbar,

        dbc.Row(
            dbc.Col(
                dbc.Card(
                    [
                        dbc.CardHeader(html.H4("Projektphase 2")),
                        dbc.CardBody(
                            [
                                html.P("Livebild der Kamera:"),

                                html.Div(
                                    html.Img(
                                        src="http://localhost:8053/video_stream",
                                        style={
                                            "maxWidth": "100%",
                                            "borderRadius": "8px",
                                            "border": "1px solid #444",
                                            "boxShadow": "0 0 12px rgba(0,0,0,0.5)"
                                        }
                                    ),
                                    style={"textAlign": "center", "marginTop": "20px"}
                                ),

                        # ----------------------------- Auswahl Modell -----------------------------
                        html.H5("Modell auswählen:"),
                        dcc.RadioItems(
                            id='model-selector',
                            options=[
                                {'label': 'Lernfähiges Modell', 'value': 'learn'},
                                {'label': 'Standardmodell', 'value': 'standard'}
                            ],
                            value='standard',  # Standardauswahl
                            labelStyle={'display': 'inline-block', 'margin-right': '20px'}
                        ),
                        html.Br(),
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
                            ],
                            className="mb-4"
                        ),
                        ])
                    ],
                    className="mb-4"
                ),
                md=8
            )
        )
    ],
    fluid=True
)

def drive_loop(selected_model):
    """Endlosschleife für die Fahrt, bis STOP gedrückt wird"""
    deep_car.drive_stop_flag = False
    while not deep_car.drive_stop_flag:
        image = deep_car.frame()

        if selected_model == 'learn':
            # Lernfähiges Modell
            angle = deep_car.model_ergebnis(image)
            deep_car.start(angle, 30)
        else:
            # Standardmodell
            mask = deep_car.adaptive_filter(image)
            angle = deep_car.calculate_angle_with_contours(mask)
            deep_car.start(angle, 30)

@app.callback(
    Output('status-output', 'children'),
    Input('start_button', 'n_clicks'),
    Input('stop_button', 'n_clicks'),
    State('model-selector', 'value')
)
def control_car(start_clicks, stop_clicks, selected_model):
    global drive_thread

    ctx = dash.callback_context
    if not ctx.triggered:
        return "Auto ist gestoppt. Wähle ein Modell und drücke START."

    button_id = ctx.triggered[0]['prop_id'].split('.')[0]

    if button_id == 'start_button':
        if drive_thread is None or not drive_thread.is_alive():
            # Thread starten
            drive_thread = threading.Thread(target=drive_loop, args=(selected_model,))
            drive_thread.start()
        return f"🚗 Fahrt gestartet mit {'lernfähigem Modell' if selected_model=='learn' else 'Standardmodell'}"

    elif button_id == 'stop_button':
        deep_car.drive_stop_flag = True
        deep_car.stop()
        return "✋ Fahrt gestoppt"

    return "Unbekannter Status"

# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8052, debug=False)
