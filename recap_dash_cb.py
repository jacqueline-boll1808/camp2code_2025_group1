import math
from dash import Dash, html, dcc, Input, Output
import dash_bootstrap_components as dbc
from flask import Flask, Response
from helpers.basisklassen_cam import Camera
import cv2
import numpy as np
from src.basecar import BaseCar
import os
import json

ACTIVATE_DRIVING = False
DEBUG = True
DRIVING_SPEED = 35
TOP_CROP = 90
BOTTOM_CROP = 360
LEFT_CROP = 60
RIGHT_CROP = 580

H_LOWER = int(200/2) #h in degree
H_UPPER = int(230/2) #h in degree

S_LOWER = int(20*255*0.01) #s in %
S_UPPER = int(100*255*0.01) #s in %

V_LOWER = int(30*255*0.01) #v in %
V_UPPER = int(60*255*0.01) #v in %

external_stylesheets = [dbc.themes.DARKLY]
server = Flask(__name__)

cam = Camera()

app = Dash(external_stylesheets=external_stylesheets, server=server)

debugFolder = "./debug/"
if not os.path.isdir(debugFolder):
    os.mkdir(debugFolder)
    print("create", debugFolder)

@server.route("/test")
def unterseite_test():
    return "Hier ist die zweite Seite"


def calculate_angle(lines):
    if isinstance(lines, np.ndarray):
        angle_sum = 0
        weight_sum = 0
        average_angle = 0
        angles_dict = dict()
        bucket_size = 5
        for line in lines:
            x1, y1, x2, y2 = line[0]

            angle = math.degrees(math.atan2(y2-y1, x2-x1))
            if angle < 0:
                angle +=180

            length = math.sqrt((x2-x1)**2 + (y2-y1)**2)
            vertical_position = y1 + y2

            weight = vertical_position**2 + length**2

            angle_sum += angle * weight
            weight_sum += weight

            angle_bucket = int((angle + bucket_size/2)/bucket_size)*bucket_size

            if angle_bucket in angles_dict:
                angles_dict.update({angle_bucket : angles_dict.get(angle_bucket) + 1})
            else:
                angles_dict.update({angle_bucket : 1})
            if DEBUG:
                print(f"angle:{angle:.2f} length:{length:.2f} weight:{weight:.2f} x1;y1: {x1};{y1} x2;y2: {x2};{y2} angle_sum:{angle_sum}")
        if weight_sum > 0:
            average_angle = angle_sum / weight_sum
            if DEBUG:
                print(angles_dict)
                print("-"*60)
                print(average_angle)
                print("*"*60)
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
            frame_blurred = cv2.blur(frame, (10,20))
            #frame_blurred = frame.copy()
            hsv = cv2.cvtColor(frame_blurred, cv2.COLOR_BGR2HSV)

            h, s, v = cv2.split(hsv)

            h_range_mask = cv2.inRange(h, H_LOWER, H_UPPER)

            # kernel = np.ones((5, 5), np.uint8)
            # h_range_mask = cv2.morphologyEx(h_range_mask, cv2.MORPH_OPEN, kernel)
            # h_range_mask = cv2.morphologyEx(h_range_mask, cv2.MORPH_CLOSE, kernel)

            s_range_mask = cv2.inRange(s, S_LOWER, S_UPPER)
            v_range_mask = cv2.inRange(v, V_LOWER, V_UPPER)

            final_mask = cv2.bitwise_and(h_range_mask, v_range_mask)
            final_mask = cv2.bitwise_and(final_mask, s_range_mask)
            
            
            edges = cv2.Canny(final_mask[TOP_CROP:BOTTOM_CROP, LEFT_CROP:RIGHT_CROP], 500, 1000)
            #contours, _ = cv2.findContours(final_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            #for cnt in contours:
                #vx, vy, x0, y0 = cv2.fitLine(cnt, cv2.DIST_L2, 0, 0.01, 0.01)
                #angle_rad = np.arctan2(vy, vx)   # in Bogenmaß
                #angle_deg = np.degrees(angle_rad) # in Grad
                #if angle_deg < 0:
                    #angle_deg += 180
            #angles_list.append(angle_deg)
            lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=10, minLineLength=20, maxLineGap=5)

            drive_line_img = frame.copy()

            if isinstance(lines, np.ndarray):
                for line in lines:
                    x1, y1, x2, y2 = line[0]
                    cv2.line(drive_line_img, (x1+LEFT_CROP,y1+TOP_CROP), (x2+LEFT_CROP,y2+TOP_CROP), (0,255,0), 2)
            
            angle=calculate_angle(lines)
            cv2.putText(drive_line_img, f"{angle}" , (40, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

            if ACTIVATE_DRIVING:
                car.drive(angle, DRIVING_SPEED)
            
            if DEBUG:
                cv2.imwrite(debugFolder + "h.jpg", cv2.cvtColor(h, cv2.COLOR_GRAY2RGB))
                cv2.imwrite(debugFolder + "s.jpg", cv2.cvtColor(s, cv2.COLOR_GRAY2RGB))
                cv2.imwrite(debugFolder + "v.jpg", cv2.cvtColor(v, cv2.COLOR_GRAY2RGB))

                cv2.imwrite(debugFolder + "h_range_mask.jpg", cv2.cvtColor(h_range_mask, cv2.COLOR_GRAY2RGB))
                cv2.imwrite(debugFolder + "s_range_mask.jpg", cv2.cvtColor(s_range_mask, cv2.COLOR_GRAY2RGB))
                cv2.imwrite(debugFolder + "v_range_mask.jpg", cv2.cvtColor(v_range_mask, cv2.COLOR_GRAY2RGB))

                cv2.imwrite(debugFolder + "edges.jpg", cv2.cvtColor(edges, cv2.COLOR_GRAY2RGB))
                cv2.imwrite(debugFolder + "final_mask.jpg", cv2.cvtColor(final_mask, cv2.COLOR_GRAY2RGB))
                
                cv2.imwrite(debugFolder + "frame.jpg", frame)
                cv2.imwrite(debugFolder + "frame_blurred.jpg", frame_blurred)
                cv2.imwrite(debugFolder + "drive_line_img.jpg", drive_line_img)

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
