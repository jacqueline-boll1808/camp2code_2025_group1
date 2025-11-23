import dash
from dash import html, dcc
from dash.dependencies import Input, Output, State

class Car:
    def drive(self, angle, speed):
        print(f"drive called with angle={angle}, speed={speed}")

car = Car()
app = dash.Dash(__name__)

app.layout = html.Div(
    [
        dcc.Interval(id='interval', interval=200, n_intervals=0),
        dcc.Slider(
            id='speed-slider',
            min=-300,
            max=300,
            step=1,
            value=0,
            vertical=True,
            marks={i: str(i) for i in range(-300, 301, 50)},
        ),
        html.Div(id='current-speed', style={'marginTop': '20px'}),
        html.Div(id='trigger-div', style={'display': 'none'})
    ]
)

# Clientside Callback
app.clientside_callback(
    """
    function(n_intervals, slider_value) {
        if(slider_value === undefined) slider_value = 0;
        const step = 30;

        if(window.keyPressed) {
            // Pfeiltaste hoch gedrückt → erhöhen
            slider_value += step;
        } else {
            // Kein Tastendruck → auf 0 "maximieren", aber nicht negativ
            slider_value -= step;
            if(slider_value < 0) slider_value = 0;
        }

        // Begrenzung auf maximal 300
        slider_value = Math.min(slider_value, 300);

        return [slider_value, "Speed setpoint: " + slider_value];
    }

    """,
    [Output('speed-slider', 'value'),
     Output('current-speed', 'children')],
    [Input('interval', 'n_intervals')],
    [State('speed-slider', 'value')]
)

# Serverseitiger Callback
@app.callback(
    Output('trigger-div', 'children'),
    Input('speed-slider', 'value'),
    State('trigger-div', 'children')
)
def send_to_car(speed, _):
    car.drive(0, speed)
    return ""

# Tastendrücke
app.index_string = """
<!DOCTYPE html>
<html>
<head>
    {%metas%}
    <title>{%title%}</title>
    {%favicon%}
    {%css%}
    <script>
        document.addEventListener("DOMContentLoaded", function() {
            window.keyPressed = false;
            document.addEventListener('keydown', function(event) {
                if(event.key === "ArrowUp") {
                    window.keyPressed = true;
                }
            });
            document.addEventListener('keyup', function(event) {
                if(event.key === "ArrowUp") {
                    window.keyPressed = false;
                }
            });
        });
    </script>
</head>
<body>
    {%app_entry%}
    <footer>
        {%config%}
        {%scripts%}
        {%renderer%}
    </footer>
</body>
</html>
"""

if __name__ == '__main__':
    app.run_server(debug=True)
