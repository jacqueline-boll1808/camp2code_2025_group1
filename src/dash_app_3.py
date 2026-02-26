# src/dash_app_3.py
import os
from flask import Flask, Response, jsonify
from dash import Dash, html, dcc
from dash.dependencies import Input, Output, State
from dash import callback_context

from src.camcar_3 import CamCar

# =====================================================================
# CAR INSTANCE
# =====================================================================
CAR = CamCar(
    stream_url=os.environ.get('CAMCAR_STREAM_URL', 'http://192.168.0.44:8080/?action=stream'),
    frame_width=int(os.environ.get('CAMCAR_WIDTH', 320)),
    frame_height=int(os.environ.get('CAMCAR_HEIGHT', 240)),
    rotate_degrees=int(os.environ.get('CAMCAR_ROTATE', 180))
)
# Startparameter wie in dash_app_2 (Slider-Defaults)
CAR.set_hsv_range(0, 0, 0, 179, 255, 70)   # falls du V_max=70 bevorzugst
# oder für „offen“:
# CAR.set_hsv_range(0, 0, 0, 179, 255, 255)

CAR.set_canny_params(100, 200)
CAR.set_hough_params(20, 20, 10)
server = Flask(__name__)
app = Dash(__name__, server=server)

# =====================================================================
# STREAM ROUTES
# =====================================================================
@server.route('/video_stream')
def video_stream():
    return Response(CAR.generate_rotated_stream(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@server.route('/filtered_stream')
def filtered_stream():
    return Response(CAR.generate_filtered_stream(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@server.route('/preproc_stream')
def preproc_stream():
    return Response(CAR.generate_preproc_stream(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@server.route('/vp_status')
def vp_status():
    return jsonify(CAR.get_status())

# =====================================================================
# LAYOUT – zwei identische Bilder + Slider-Steuerung
# =====================================================================
app.layout = html.Div([
    html.H2('Dash Control – Manuelle Steuerung (Slider) – v3'),

    # --- Manual Controls ---
    html.Div([
        html.H3('Manuelle Fahrzeug-Steuerung'),

        html.Label('Steering Angle (45 = links, 90 = gerade, 135 = rechts)'),
        dcc.Slider(id='manual-steering', min=45, max=135, step=1, value=90,
                   marks={45:'45', 90:'90', 135:'135'}, updatemode='drag'),
        html.Br(),

        html.Label('Speed (-100 rückwärts, +100 vorwärts)'),
        dcc.Slider(id='manual-speed', min=-100, max=100, step=1, value=0,
                   marks={-100:'-100', 0:'0', 100:'100'}, updatemode='drag'),
        html.Br(),

        html.Label('Fahrtrichtung'),
        dcc.Dropdown(id='manual-direction', options=[
            {'label':'Vorwärts','value':'forward'},
            {'label':'Rückwärts','value':'reverse'}
        ], value='forward', clearable=False, style={'width':'220px'}),
        html.Br(),

        html.Button('Drive', id='btn-manual-drive', n_clicks=0,
                    style={'backgroundColor':'#0a0','color':'white','marginRight':'10px'}),
        html.Button('Stop', id='btn-manual-stop', n_clicks=0,
                    style={'backgroundColor':'#a00','color':'white'}),
        html.Div(id='manual-drive-status', style={'marginTop':'10px','fontWeight':'bold'})
    ], style={'padding':'12px','border':'1px solid #444','marginBottom':'20px'}),

    # --- Two images like camcar_2: left=Edges+Overlay, right=Original ---
    html.Div([
        html.Div([
            html.H3("Edges + Overlay"),
            html.Img(
                id="filtered-img",
                src="/filtered_stream",
                style={
                    "width": "320px",
                    "height": "240px",
                    "border": "2px solid #0ff",
                    "marginRight": "20px"
                }
            ),
        ], style={"display": "inline-block"}),

        html.Div([
            html.H3("Original"),
            html.Img(
                id="right-img",
                src="/video_stream",
                style={
                    "width": "320px",
                    "height": "240px",
                    "border": "2px solid #888"
                }
            ),
        ], style={"display": "inline-block"}),
    ])
])

# =====================================================================
# LIVE SLIDER CALLBACKS
# =====================================================================
@app.callback(Output('manual-steering','value'), Input('manual-steering','value'))
def cb_angle(val):
    CAR.manual_angle = int(val)
    return val

@app.callback(Output('manual-speed','value'), Input('manual-speed','value'))
def cb_speed(val):
    CAR.manual_speed = int(val)
    return val

@app.callback(Output('manual-direction','value'), Input('manual-direction','value'))
def cb_dir(val):
    if val == 'reverse':
        CAR.manual_speed = -abs(CAR.manual_speed)
    else:
        CAR.manual_speed = abs(CAR.manual_speed)
    return val

# =====================================================================
# DRIVE / STOP BUTTON
# =====================================================================
@app.callback(
    Output('manual-drive-status','children'),
    Input('btn-manual-drive','n_clicks'),
    Input('btn-manual-stop','n_clicks'),
    State('manual-steering','value'),
    State('manual-speed','value'),
    State('manual-direction','value')
)
def cb_drive(n_drive, n_stop, steering, speed, direction):
    ctx = callback_context
    if not ctx.triggered:
        return ''
    btn = ctx.triggered[0]['prop_id'].split('.')[0]

    if btn == 'btn-manual-stop':
        CAR.manual_override = False
        CAR.manual_speed = 0
        try:
            CAR.drive(angle=None, speed=0)
        except Exception:
            pass
        return 'STOP → Autosteering aktiv.'

    if btn == 'btn-manual-drive':
        CAR.manual_override = True
        spd = -abs(speed) if direction == 'reverse' else abs(speed)
        CAR.manual_angle = int(steering)
        CAR.manual_speed = int(spd)
        try:
            CAR.drive(angle=CAR.manual_angle, speed=CAR.manual_speed)
        except Exception:
            pass
        return f'Manuell aktiv → angle={CAR.manual_angle}, speed={CAR.manual_speed}'

    return ''

# =====================================================================
# START
# =====================================================================
def start_dash():
    app.run_server(host='0.0.0.0', port=8050, debug=False, use_reloader=False)