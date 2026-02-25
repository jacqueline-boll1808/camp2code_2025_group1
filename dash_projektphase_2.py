import dash
from dash import html, dcc
import dash_bootstrap_components as dbc

external_stylesheets = [dbc.themes.DARKLY]
app = dash.Dash(__name__, external_stylesheets=external_stylesheets)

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
                                )
                            ]
                        )
                    ],
                    className="mb-4"
                ),
                md=8
            )
        )
    ],
    fluid=True
)

# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8052, debug=False)
