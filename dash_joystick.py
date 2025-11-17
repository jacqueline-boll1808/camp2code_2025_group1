from dash import Dash, html, Input, Output, callback
import dash_daq as daq
from src.soniccar import SonicCar

sonic_car = SonicCar()
app = Dash()

app.layout = html.Div([
    daq.Joystick(
        id='my-joystick-1',
        label="RasperryPi-Joystick",
        angle=0
    ),
    html.Div(id='joystick-output-1')
])

@callback(
    Output('joystick-output-1', 'children'),
    Input('my-joystick-1', 'angle'),
    Input('my-joystick-1', 'force')
)

def update_output(angle, force):
    if angle is None or force is None:
        return "Warte auf Joystick-Daten..."
    try:
        sonic_car.drive(max(180-angle, 135), 0)
    except Exception as e:
        return f"Fehler beim Fahren: {e}"
    return [f'Angle is {angle}', html.Br(), f'Force is {force}']

if __name__ == '__main__':
    app.run(debug=True)