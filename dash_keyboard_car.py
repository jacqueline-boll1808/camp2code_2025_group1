import dash
from dash import html, dcc
from dash.dependencies import Input, Output, State

class Car:
    def drive(self, angle, speed):
        print(f"drive called with angle={angle}, speed={speed}")

car = Car()

# ----------------------------
# Parameter
# ----------------------------
MAX_SPEED = 100
MIN_SPEED = -30
STEP_POS = 30
STEP_NEG = 20

# ----------------------------
# Dash App
# ----------------------------
app = dash.Dash(__name__)

app.layout = html.Div(
    [
        dcc.Interval(id='interval', interval=200, n_intervals=0),
        dcc.Slider(
            id='speed-slider',
            min=MIN_SPEED,
            max=MAX_SPEED,
            step=1,
            value=0,
            vertical=True,
            marks={i: str(i) for i in range(MIN_SPEED, MAX_SPEED+1, 10)},
            tooltip={"placement": "top", "always_visible": True}
        ),
        html.Div(id='current-speed', style={'marginTop': '20px'}),
        html.Div(id='trigger-div', style={'display': 'none'})
    ]
)

# ----------------------------
# Clientside Callback
# ----------------------------
# ----------------------------
# Clientside Callback
# ----------------------------
app.clientside_callback(
    f"""
    function(n_intervals, slider_value) {{
        const MAX_SPEED = {MAX_SPEED};
        const MIN_SPEED = {MIN_SPEED};
        const STEP_POS = {STEP_POS};
        const STEP_NEG = {STEP_NEG};

        if(slider_value === undefined) slider_value = 0;

        if(window.keyPressedUp) {{
            // Pfeiltaste hoch: Speed erhöhen
            slider_value += STEP_POS;
        }} 
        else if(window.keyPressedDown) {{
            // Pfeiltaste runter: Negativspeed erhöhen (in negativer Richtung)
            slider_value -= STEP_NEG;
        }}
        else {{
            // Keine Taste: Speed läuft Richtung 0
            if(slider_value > 0) {{
                slider_value -= STEP_POS;
                if(slider_value < 0) slider_value = 0;
            }} else if(slider_value < 0) {{
                slider_value += STEP_NEG;  // korrekt Richtung 0
                if(slider_value > 0) slider_value = 0;
            }}
        }}

        // Clamp Speed
        slider_value = Math.min(slider_value, MAX_SPEED);
        slider_value = Math.max(slider_value, MIN_SPEED);

        return [slider_value, "Speed setpoint: " + slider_value];
    }}
    """,
    [Output('speed-slider', 'value'),
     Output('current-speed', 'children')],
    [Input('interval', 'n_intervals')],
    [State('speed-slider', 'value')]
)



# ----------------------------
# Serverseitiger Callback
# ----------------------------
@app.callback(
    Output('trigger-div', 'children'),
    Input('speed-slider', 'value'),
    State('trigger-div', 'children')
)
def send_to_car(speed, _):
    car.drive(0, speed)
    return ""

# ----------------------------
# Tastendrücke
# ----------------------------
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
            window.keyPressedUp = false;
            window.keyPressedDown = false;

            document.addEventListener('keydown', function(event) {
                if(event.key === "ArrowUp") window.keyPressedUp = true;
                if(event.key === "ArrowDown") window.keyPressedDown = true;
            });
            document.addEventListener('keyup', function(event) {
                if(event.key === "ArrowUp") window.keyPressedUp = false;
                if(event.key === "ArrowDown") window.keyPressedDown = false;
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
    app.run_server(host='0.0.0.0', port=8050, debug=True)
