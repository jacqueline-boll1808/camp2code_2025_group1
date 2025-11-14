
from dash import Dash, dcc, html

app = Dash(__name__)
app.layout = html.Div([
    html.H2("Test Slider"),
    dcc.Slider(id="speed_slider", min=0, max=10, step=1, value=5, marks={i: str(i) for i in range(0, 11)})
])

if __name__ == "__main__":
    app.run_server(debug=True)
