import dash
from dash import html, dcc
import dash_bootstrap_components as dbc
import subprocess
import time
import os

external_stylesheets = [dbc.themes.DARKLY]
app = dash.Dash(__name__, external_stylesheets=external_stylesheets)
dirpath = os.path.dirname(os.path.abspath(__file__))

# Dashboards starten
subprocess.Popen(["python3", dirpath + "/dash_app.py"])
subprocess.Popen(["python3", dirpath + "/dash_calibration.py"])
subprocess.Popen(["python3", dirpath + "/dash_projektphase_2.py"])

time.sleep(2)

# -----------------------------
# NAVIGATION BAR
# -----------------------------
navbar = dbc.NavbarSimple(
    brand="Camp2Code Gruppe 1",
    brand_href="#",
    color="primary",
    dark=True,
    children=[
        dbc.NavItem(dbc.NavLink("Projektphase 1", href="http://localhost:8051")),
        dbc.NavItem(dbc.NavLink("Projektphase 2", href="http://localhost:8052")),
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

        dbc.Card(
            [
                dbc.CardHeader(html.H4("Dash-Übersicht")),
                dbc.CardBody(
                    [
                        html.P("Willkommen im Camp2Code Dashboard!"),
                        html.P("Bitte wählen Sie eine der Anwendungen oben in der Navigation.")
                    ]
                )
            ],
            className="mb-4"
        )
    ],
    fluid=True
)

# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050, debug=False)
