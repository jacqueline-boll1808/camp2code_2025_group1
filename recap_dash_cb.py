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
DRIVING_SPEED = 30
ANGLE_MULTIPLIER = 1.0

GRID_SIZE = 5
GRID_ANGLES = [[[ 88,150],[ 88,150],[ 30,150],[ 30, 92],[ 30, 92]],
               [[ 10, 92],[ 10,110],[ 10,170],[ 70,170],[ 88,170]],
               [[ 88, 92],[ 10,170],[ 10,170],[ 10,170],[ 88, 92]],
               [[ 88, 92],[ 10,170],[ 10,170],[ 10,170],[ 88, 92]],
               [[ 88, 92],[  0,  0],[  0,  0],[  0,  0],[ 88, 92]]]

IMAGE_WIDTH = 640
IMAGE_HEIGHT = 480

H_LOWER = int(200/2) #h in degree
H_UPPER = int(230/2) #h in degree

S_LOWER = int(20*255*0.01) #s in %
S_UPPER = int(100*255*0.01) #s in %

V_LOWER = int(30*255*0.01) #v in %
V_UPPER = int(80*255*0.01) #v in %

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


def calculate_angle(lines, image_height=480, image_width=640):
    good_lines = []
    bad_lines = []
    if isinstance(lines, np.ndarray):
        angle_sum = 0
        weight_sum = 0
        steering_angle = 0
        for line in lines:
            x1, y1, x2, y2 = line[0]

            angle = math.degrees(math.atan2(y2-y1, x2-x1))
            if angle < 0:
                angle +=180

            length = math.sqrt((x2-x1)**2 + (y2-y1)**2)
            center_x = (x1 + x2) / 2
            center_y = (y1 + y2) / 2
            grid_x = int(center_x/(IMAGE_WIDTH/GRID_SIZE))
            grid_y = int(center_y/(IMAGE_HEIGHT/GRID_SIZE))

            if GRID_ANGLES[grid_y][grid_x][0] < angle < GRID_ANGLES[grid_y][grid_x][1]:
                good_lines.append(line)
                        
                weight = center_y**2 + length**2

                angle_sum += angle * weight
                weight_sum += weight

                if DEBUG:
                    print(f"angle:{angle:.2f} length:{length:.2f} weight:{weight:.2f} x1;y1: {x1};{y1} x2;y2: {x2};{y2} angle_sum:{angle_sum}")

            else:
                bad_lines.append(line)
                print(f"angle:{angle:.2f} length:{length:.2f} x1;y1: {x1};{y1} x2;y2: {x2};{y2} --- BAD LINE ---")
        if weight_sum > 0:
            steering_angle = (angle_sum / weight_sum) * ANGLE_MULTIPLIER
            if DEBUG:
                print(steering_angle)
                print("*"*60)
            return int(steering_angle), np.array(good_lines), np.array(bad_lines)
    return None, np.array(good_lines), np.array(bad_lines)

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

        ignore_mask = cv2.imread('ignore-mask.png',cv2.IMREAD_GRAYSCALE)


        while True:
            frame = cam.get_frame()
            frame_blurred = cv2.blur(frame, (10,20))
            #frame_blurred = frame.copy()
            hsv = cv2.cvtColor(frame_blurred, cv2.COLOR_BGR2HSV)

            h, s, v = cv2.split(hsv)

            h_range_mask = cv2.inRange(h, H_LOWER, H_UPPER)

            s_range_mask = cv2.inRange(s, S_LOWER, S_UPPER)
            v_range_mask = cv2.inRange(v, V_LOWER, V_UPPER)

            final_mask = cv2.bitwise_and(h_range_mask, v_range_mask)
            final_mask = cv2.bitwise_and(final_mask, s_range_mask)
                        
            edges = cv2.Canny(final_mask, 500, 1000)
            edges_cropped = cv2.bitwise_and(edges, ignore_mask)

            lines = cv2.HoughLinesP(edges_cropped, 1, np.pi / 180, threshold=10, minLineLength=20, maxLineGap=5)

            drive_line_img = frame.copy()
            for x in range(GRID_SIZE-1):
                cv2.line(drive_line_img, (int(IMAGE_WIDTH/GRID_SIZE)*(x+1),0), (int(IMAGE_WIDTH/GRID_SIZE)*(x+1),IMAGE_HEIGHT), (128,128,128), 1)
            for y in range(GRID_SIZE-1):
                cv2.line(drive_line_img, (0,int(IMAGE_HEIGHT/GRID_SIZE)*(y+1)), (IMAGE_WIDTH,int(IMAGE_HEIGHT/GRID_SIZE)*(y+1)), (128,128,128), 1)


            angle, good_lines, bad_lines=calculate_angle(lines)

            if isinstance(good_lines, np.ndarray):
                for line in good_lines:
                    x1, y1, x2, y2 = line[0]
                    cv2.line(drive_line_img, (x1,y1), (x2,y2), (0,255,0), 2)
            
            if isinstance(bad_lines, np.ndarray):
                for line in bad_lines:
                    x1, y1, x2, y2 = line[0]
                    cv2.line(drive_line_img, (x1,y1), (x2,y2), (0,0,255), 2)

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
                cv2.imwrite(debugFolder + "edges_cropped.jpg", cv2.cvtColor(edges_cropped, cv2.COLOR_GRAY2RGB))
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
