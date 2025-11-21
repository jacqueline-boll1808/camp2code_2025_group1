import dash
from dash import html, dcc
import cv2, base64

app = dash.Dash(__name__)

cap = cv2.VideoCapture(0)  # Raspberry Pi Kamera

def get_frame():
    ret, frame = cap.read()
    _, buffer = cv2.imencode('.jpg', frame)
    return f"data:image/jpeg;base64,{base64.b64encode(buffer).decode()}"

app.layout = html.Div([
    html.H3("Live Kamera"),
    html.Img(id="live-image", style={"width": "640px"}),
    dcc.Interval(id="interval", interval=200, n_intervals=0)  # alle 200ms
])

@app.callback(
    dash.Output("live-image", "src"),
    dash.Input("interval", "n_intervals")
)
def update_image(n):
    return get_frame()

if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=8050)