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

ACTIVATE_DRIVING = True
DEBUG = True
DRIVING_SPEED = 30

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
        average_angle = 0
        angles_dict = dict()
        bucket_size = 5
        for line in lines:
            x1, y1, x2, y2 = line[0]

            angle = math.degrees(math.atan2(y2-y1, x2-x1))
            if angle < 0:
                angle +=180

            length = math.sqrt((x2-x1)**2 + (y2-y1)**2)
            center_x = (x1 + x2) / 2
            center_y = (y1 + y2) / 2

            baseline=0

            if angle < 90:
                #checking if it crosses left edge
                winkel_y = angle
                winkel_b = 90
                winkel_a = 180-winkel_y-winkel_b
                seite_a = image_height - center_y

                #b = a × sin beta / sin alpha
                seite_b = seite_a * math.sin(math.radians(winkel_b)) / math.sin(math.radians(winkel_a))

                #c = b × sin gamma / sin beta
                seite_c = seite_b * math.sin(math.radians(winkel_y)) / math.sin(math.radians(winkel_b))
                baseline=center_x-seite_c
            elif angle > 90:
                winkel_y = 180-angle
                winkel_a = 90
                winkel_b = 180-winkel_y-winkel_a
                seite_b = image_height - center_y

                #c = b × sin gamma / sin beta
                seite_c = seite_b * math.sin(math.radians(winkel_y)) / math.sin(math.radians(winkel_b))

                #a = c × sin alpha / sin gamma
                seite_a = seite_c * math.sin(math.radians(winkel_a)) / math.sin(math.radians(winkel_y))
                baseline=center_x+seite_c
            #print(f"Seite a: {seite_a} Seite b: {seite_b} - SEITE C: {seite_c} - Winkel a {winkel_a} Winkel b: {winkel_b} Winkel y: {winkel_y}")
            print(f"baseline: {baseline}")



            if not (0 < baseline < image_width) or 30 < angle < 150:
                good_lines.append(line)
                        
                weight = center_y**2 + length**2

                angle_sum += angle * weight
                weight_sum += weight

                if DEBUG:
                    print(f"angle:{angle:.2f} length:{length:.2f} weight:{weight:.2f} x1;y1: {x1};{y1} x2;y2: {x2};{y2} angle_sum:{angle_sum}")

                angle_bucket = int((angle + bucket_size/2)/bucket_size)*bucket_size

                if angle_bucket in angles_dict:
                    angles_dict.update({angle_bucket : angles_dict.get(angle_bucket) + weight})
                else:
                    angles_dict.update({angle_bucket : weight})
                
                max_angle_bucket = None
                max_dict_weight = 0
                for key in angles_dict:
                    bucket_weight = angles_dict.get(key)
                    if bucket_weight > max_dict_weight:
                        max_dict_weight = bucket_weight
                        max_angle_bucket = key
            else:
                bad_lines.append(line)
                print(f"angle:{angle:.2f} length:{length:.2f} x1;y1: {x1};{y1} x2;y2: {x2};{y2} --- BAD LINE ---")
        if weight_sum > 0:
            average_angle = angle_sum / weight_sum
            if DEBUG:
                print(angles_dict)
                print("-"*60)
                print(max_angle_bucket)
                print("-"*60)
                print(average_angle)
                print("*"*60)
            return int((average_angle + bucket_size/2)/bucket_size)*bucket_size, np.array(good_lines), np.array(bad_lines)
            #return max_angle_bucket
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
