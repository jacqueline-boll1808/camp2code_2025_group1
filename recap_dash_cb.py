import math
from dash import Dash, html, dcc, Input, Output
import dash_bootstrap_components as dbc
from flask import Flask, Response
from helpers.basisklassen_cam import Camera
import cv2
import numpy as np
from src.basecar import BaseCar

external_stylesheets = [dbc.themes.DARKLY]
server = Flask(__name__)

cam = Camera()

app = Dash(external_stylesheets=external_stylesheets, server=server)

@server.route("/test")
def unterseite_test():
    return "Hier ist die zweite Seite"


def calculate_angle(lines):
    if isinstance(lines, np.ndarray):
        angle_sum = 0
        length_sum = 0
        for line in lines:
            x1, y1, x2, y2 = line[0]

            length = math.sqrt((x2-x1)**2 + (y2-y1)**2)
            length_sum += length

            angle = 90-math.degrees(math.atan2(y2-y1, x2-x1))
            angle_sum += angle * length
        average_angle = angle_sum / length_sum
        if average_angle > 135:
            average_angle = 135
        elif average_angle < 45:
            average_angle = 45
        return int(average_angle + 0.5)
    return 0


def generate_stream(cam):
    try:
        calibrated_references = [300, 300, 300, 300, 300]
        try:
            with open("helpers/config.json", "r") as f:
                data = json.load(f)
                turning_offset = data["turning_offset"]
                forward_A = data["forward_A"]
                forward_B = data["forward_B"]
        except:
            print("Keine geeignete Datei config.json gefunden!")
            turning_offset = 0
            forward_A = 0
            forward_B = 0
        else:
            print("config.json geladen...")
        car = BaseCar(turning_offset, forward_A, forward_B)


        while True:
            frame = cam.get_frame()
            frame_blurred = cv2.blur(frame, (20,20))
            hsv = cv2.cvtColor(frame_blurred, cv2.COLOR_BGR2HSV)

            h, s, v = cv2.split(hsv)

            hsv_lower = np.array([95, 128, 51]) # 190/2, 50% * 255, 20%*255
            hsv_upper = np.array([110, 255, 255]) # 210/2, 100%*255, 50%*255


            hsv_range_mask = cv2.inRange(hsv, hsv_lower, hsv_upper)
            #h_adaptive_thresh_mask = cv2.adaptiveThreshold(h, 255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 351, 2)
            s_adaptive_thresh_mask = cv2.adaptiveThreshold(s, 255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 351, 2)
            v_adaptive_thresh_mask = cv2.adaptiveThreshold(v, 255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 351, 2)

            kernel = np.ones((5, 5), np.uint8)
            hsv_range_mask = cv2.dilate(hsv_range_mask, kernel, iterations=1)
            s_adaptive_thresh_mask = cv2.dilate(s_adaptive_thresh_mask, kernel, iterations=1)
            v_adaptive_thresh_mask = cv2.dilate(v_adaptive_thresh_mask, kernel, iterations=1)

            final_mask = cv2.bitwise_and(hsv_range_mask, s_adaptive_thresh_mask)
            final_mask = cv2.bitwise_and(final_mask, v_adaptive_thresh_mask)

            final_mask = cv2.erode(final_mask, kernel, iterations=1)


            edges = cv2.Canny(final_mask, 500, 1000)

            lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=10, minLineLength=10, maxLineGap=10)

            #drive_line_img = cv2.cvtColor(cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY),cv2.COLOR_GRAY2RGB)
            drive_line_img = frame.copy()

            if isinstance(lines, np.ndarray):
                for line in lines:
                    x1, y1, x2, y2 = line[0]
                    cv2.line(drive_line_img, (x1,y1), (x2,y2), (0,255,0), 2)
            
            angle=calculate_angle(lines)
            cv2.putText(drive_line_img, f"{angle}" , (40, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

            car.drive(angle, 35)

            _, frame_as_jpeg = cv2.imencode(".jpeg", drive_line_img)
            frame_in_bytes = frame_as_jpeg.tobytes()

            frame_as_string = (b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n\r\n' + frame_in_bytes + b'\r\n\r\n')
            
            yield frame_as_string
    except KeyboardInterrupt:
        car.drive(0,0)
        print("...detected CTRL+C")
        print("Exit...")


@server.route("/video_stream")
def video_stream():
    return Response(generate_stream(cam), mimetype='multipart/x-mixed-replace; boundary=frame')



app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("Hallo Projektphase"),
            html.P("Test", id="test"),
            html.Div(html.Img(src="/video_stream"))
        ]),
        dbc.Col([
            dcc.RangeSlider(id="slider-h", min=0, max=180),
            dcc.RangeSlider(id="slider-s", min=0, max=255),
            dcc.RangeSlider(id="slider-v", min=0, max=255),
        ],
        width=6)
    ])
    

])

@app.callback(
    Output("test", "children"),
    Input("slider-h", "value"),
    Input("slider-s", "value"),
    Input("slider-v", "value"),
)
def update_p(value_h, value_s, value_v):
    return_value = f"Die Einstelungen sind: {value_h}, {value_s}, {value_v}"
    return return_value


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=False)
