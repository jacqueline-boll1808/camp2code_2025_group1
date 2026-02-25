import dash
from dash import html, dcc
from dash.dependencies import Input, Output
import requests
import cv2
import numpy as np
import math
from operator import itemgetter
from src.soniccar import SonicCar

# ======================================================
STREAM_URL = "http://192.168.0.44:8080/?action=stream"
FRAME_WIDTH = 320
FRAME_HEIGHT = 240
ROTATE_DEGREES = 180
REJECT_DEGREE_TH = 4.0
MID_X_FACTOR = 0.5   # frei wählbar
MID_Y_FACTOR = 0.7   # frei wählbar
if ROTATE_DEGREES == 180:
    MID_X_FACTOR = 1 - MID_X_FACTOR
    MID_Y_FACTOR = 1 - MID_Y_FACTOR

MID_X = int(FRAME_WIDTH * MID_X_FACTOR)
MID_Y = int(FRAME_HEIGHT * MID_Y_FACTOR)


car = SonicCar()

# ======================================================
def get_frame_from_mjpg(url):
    try:
        r = requests.get(url, stream=True, timeout=2)
        bytes_data = b''
        for chunk in r.iter_content(chunk_size=1024):
            bytes_data += chunk
            a = bytes_data.find(b'\xff\xd8')
            b = bytes_data.find(b'\xff\xd9')
            if a != -1 and b != -1:
                jpg = bytes_data[a:b+2]
                bytes_data = bytes_data[b+2:]
                img = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                return img
    except:
        return None
    return None

from operator import itemgetter

def FilterLines(lines):
    if lines is None:
        return []

    FinalLines = []
    REJ = REJECT_DEGREE_TH
    MIN_M = math.tan(math.radians(REJ))                   # untere Steigungsgrenze
    MAX_M = math.tan(math.radians(90 - REJ))              # obere Steigungsgrenze

    for L in lines:
        x1, y1, x2, y2 = L[0]  # schnellster Zugriff

        dx = x2 - x1
        dy = y2 - y1

        # vertikal behandeln
        if dx == 0:
            m = 1e9
        else:
            m = dy / dx

        # schneller Steigungstest ohne atan()
        if not (MIN_M <= abs(m) <= MAX_M):
            continue

        # Länge vergleichen ohne sqrt (teuer)
        length2 = dx*dx + dy*dy
        if length2 > 2000 * 2000:   # gleiche Logik wie vorher, nur schneller
            continue

        c = y2 - m * x2
        FinalLines.append([x1, y1, x2, y2, m, c, length2])

    # nur Top 10 — schneller sort
    if len(FinalLines) > 10:
        FinalLines = sorted(FinalLines, key=itemgetter(6), reverse=True)[:10]

    return FinalLines

# ======================================================
# def FilterLines(Lines):
#     FinalLines = []
#     for Line in Lines:
#         [[x1, y1, x2, y2]] = Line
#         x1, y1, x2, y2 = float(x1), float(y1), float(x2), float(y2)
#         if any(np.isnan(v) for v in [x1, y1, x2, y2]):
#             continue
#         dx = x2 - x1
#         dy = y2 - y1
#         if abs(dx) < 1e-6:
#             m = 1e9
#         else:
#             m = dy / dx
#         c = y2 - m * x2
#         theta = abs(np.degrees(np.arctan(m)))
#         if not (REJECT_DEGREE_TH <= theta <= 90 - REJECT_DEGREE_TH):
#             continue
#         length = np.sqrt(dx*dx + dy*dy)
#         if length > 2000:
#             continue
#         FinalLines.append([x1, y1, x2, y2, m, c, length])
#     if len(FinalLines) > 10:
#         FinalLines = sorted(FinalLines, key=lambda x: x[-1], reverse=True)[:10]
#     return FinalLines

# ======================================================
def GetHoughLinesP(Image):
    gray = cv2.cvtColor(Image, cv2.COLOR_BGR2GRAY)
    #blur = cv2.GaussianBlur(gray, (5, 5), 1)
    blur = cv2.blur(gray, (3,3))
    #edges = cv2.Canny(blur, 40, 255)
    edges = cv2.Canny(blur, 50, 150, L2gradient=False)
    #edges = cv2.Canny(gray, 50, 150)    #testweise, performance+
    #lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=50, minLineLength=10, maxLineGap=15)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=30, minLineLength=25, maxLineGap=20)
    return FilterLines(lines) if lines is not None else []

def GetHoughLinesFromP(lines, img_shape=(FRAME_HEIGHT, FRAME_WIDTH)):
    h, w = img_shape
    extrapolated = []
    for line in lines:
        x1, y1, x2, y2 = line[:4]
        if x2 - x1 != 0:
            m = (y2 - y1) / (x2 - x1)
            c = y1 - m * x1
            y0 = m*0 + c
            yw = m*w + c
            x0 = (0 - c)/m if m!=0 else x1
            xh = (h - c)/m if m!=0 else x2
            pts = [(0,int(np.clip(y0,0,h))), (w,int(np.clip(yw,0,h))),
                   (int(np.clip(x0,0,w)),0), (int(np.clip(xh,0,w)),h)]
            valid_pts = [p for p in pts if 0<=p[0]<=w and 0<=p[1]<=h]
            if len(valid_pts)>=2:
                extrapolated.append([valid_pts[0][0],valid_pts[0][1],
                                     valid_pts[1][0],valid_pts[1][1]])
        else:
            extrapolated.append([x1,0,x2,h])
    return extrapolated

# ======================================================
def perp(a):
    b = np.empty_like(a)
    b[0] = -a[1]
    b[1] = a[0]
    return b

def seg_intersect(s1, s2):
    da = s1[0] - s1[1]
    db = s2[0] - s2[1]
    dp = s1[0] - s2[0]
    dap = perp(da)
    denom = np.dot(dap, db)
    if denom == 0:
        return np.array([np.nan, np.nan])
    num = np.dot(dap, dp)
    return (num / denom.astype(float)) * db + s2[0]

import math
import numpy as np

import math
import numpy as np

import math
import numpy as np

def GetVanishingPointFromSegments(segments, method="median"):
    """
    Berechnet den Vanishing Point aus einer Liste von Liniensegmenten.
    
    Args:
        segments: Liste von Liniensegmenten, z.B. [[ [x1,y1], [x2,y2] ], ...]
        method: "mean", "median" oder "algorithm_1"
    
    Returns:
        vp: np.array([x, y]) oder None, falls keine Schnittpunkte gefunden wurden
    """
    if method in ["mean", "median"]:
        intersections = []
        for i, s1 in enumerate(segments):
            for j, s2 in enumerate(segments[i:], start=i):
                if i != j:
                    pt = seg_intersect(s1, s2)
                    if not np.isnan(pt).any():
                        intersections.append(pt)
        if len(intersections) == 0:
            return None
        intersections = np.array(intersections)
        if method == "median":
            vp = np.median(intersections, axis=0).astype(int)
        else:
            vp = np.mean(intersections, axis=0).astype(int)
        return vp
    
    elif method == "algorithm_1":
        MinError = float('inf')
        vp = None

        for i in range(len(segments)):
            for j in range(i+1, len(segments)):
                # Segment 1
                x1, y1 = segments[i][0]
                x2, y2 = segments[i][1]
                m1 = (y2 - y1) / (x2 - x1) if (x2 - x1) != 0 else 1e9
                c1 = y1 - m1 * x1

                # Segment 2
                x3, y3 = segments[j][0]
                x4, y4 = segments[j][1]
                m2 = (y4 - y3) / (x4 - x3) if (x4 - x3) != 0 else 1e9
                c2 = y3 - m2 * x3

                # Intersection
                if m1 != m2:
                    x0 = (c2 - c1) / (m1 - m2)
                    y0 = m1 * x0 + c1

                    # Fehler berechnen: Abstand zu allen Segmenten
                    err = 0
                    for k in range(len(segments)):
                        xk1, yk1 = segments[k][0]
                        xk2, yk2 = segments[k][1]
                        mk = (yk2 - yk1) / (xk2 - xk1) if (xk2 - xk1) != 0 else 1e9
                        ck = yk1 - mk * xk1

                        # Abstand des VP senkrecht zur Linie
                        m_perp = -1 / mk if mk != 0 else 1e9
                        c_perp = y0 - m_perp * x0
                        if mk != m_perp:
                            x_int = (c_perp - ck) / (mk - m_perp)
                            y_int = mk * x_int + ck
                            dist = math.sqrt((x_int - x0)**2 + (y_int - y0)**2)
                            err += dist**2

                    err = math.sqrt(err)
                    if err < MinError:
                        MinError = err
                        vp = np.array([x0, y0])

        if vp is not None:
            vp = vp.astype(int)
        return vp

# ======================================================
app = dash.Dash(__name__)

# ======================================================
app.layout = html.Div([
    html.H2("Live Kamera + Vanishing Point"),

    # Anzeige der aktuellen VP-Methode
    html.Div(id="vp-method-display", style={"marginBottom": "10px", "fontWeight": "bold"}),

    html.Div([
        html.Img(id="stream-img", src=STREAM_URL,
                 style={"width": f"{FRAME_WIDTH}px", "height": f"{FRAME_HEIGHT}px",
                        "border": "1px solid #ccc",
                        "transform": f"rotate({ROTATE_DEGREES}deg)",
                        "transform-origin": "center center",
                        "position": "absolute"}),
        html.Canvas(id="vp-canvas",
                    width=FRAME_WIDTH, height=FRAME_HEIGHT,
                    style={"border": "1px solid #ccc",
                           "position": "absolute", "left": 0, "top": 0})
    ], style={"position": "relative", "width": f"{FRAME_WIDTH}px", "height": f"{FRAME_HEIGHT}px"}),

    # Neue Anzeige für Lenkwinkel
    html.Div(id="steering-angle-display",
         style={"marginBottom": "10px", "fontWeight": "bold"}),

    html.Div([
        dcc.Dropdown(
            id="line-mode",
            options=[
                {"label": "Gefilterte Linien", "value": "detected_lines"},
                {"label": "Extrapolierte Linien", "value": "extrapolated_lines"}
            ],
            value="detected_lines",
            clearable=False,
            style={"width": "200px"}
        ),
        dcc.Dropdown(
            id="vp-method",
            options=[
                {"label": "Mean", "value": "mean"},
                {"label": "Median", "value": "median"},
                {"label": "Algorithm 1", "value": "algorithm_1"}
            ],
            value="median",
            clearable=False,
            style={"width": "200px", "marginLeft": "10px"}
        )
    ], style={"marginTop": "10px", "display": "flex"}),

    dcc.Interval(id="update-interval", interval=500, n_intervals=0),
    dcc.Store(id="lines-data")
])

# ======================================================
@app.callback(
    Output("vp-method-display", "children"),
    Input("vp-method", "value")
)
def update_method_display(method):
    return f"Aktuelle VP-Methode: {method}"


# ======================================================
@app.callback(
    Output("lines-data", "data"),
    Input("update-interval", "n_intervals"),
    Input("line-mode", "value"),
    Input("vp-method", "value")
)
def update_lines(n, line_mode, vp_method):
    frame = get_frame_from_mjpg(STREAM_URL)
    if frame is None:
        return {"lines": [], "vp": None}
    frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
    if ROTATE_DEGREES == 90:
        frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
    elif ROTATE_DEGREES == 180:
        frame = cv2.rotate(frame, cv2.ROTATE_180)
    elif ROTATE_DEGREES == 270:
        frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)

    lines = GetHoughLinesP(frame)
    if line_mode == "extrapolated_lines":
        lines = GetHoughLinesFromP(lines)


    segments = [np.array([[x1, y1], [x2, y2]]) for x1, y1, x2, y2, *rest in lines]
    #vp = GetVanishingPointFromSegments(segments, method="median")
    #vp = GetVanishingPointFromSegments(segments, method="algorithm_1")
    vp = GetVanishingPointFromSegments(segments, method=vp_method)
    if vp is not None:
        dx_raw = vp[0] - MID_X     # enthält negatives Vorzeichen!
        dx = abs(dx_raw)           # aber nur dieser Wert wird für atan2 genutzt
        dy = abs(vp[1] - 0)        # wie du es brauchst

        sign = 1 if dx_raw >= 0 else -1
        angle_deg = sign * math.degrees(math.atan2(dx, dy))
    else:
        angle_deg = None



    # Mittellinien hinzufügen
    #mid_x = FRAME_WIDTH // 2
    #mid_y = FRAME_HEIGHT // 2
    #lines.append([mid_x, 0, mid_x, FRAME_HEIGHT, "mid"])   # vertikale Mittellinie
    #lines.append([0, mid_y, FRAME_WIDTH, mid_y, "mid"])    # horizontale Mittellinie
    lines.append([MID_X, 0, MID_X, FRAME_HEIGHT, "mid"])   # vertikale Mittellinie
    lines.append([0, MID_Y, FRAME_WIDTH, MID_Y, "mid"])    # horizontale Mittellinie

    lines_json = [{"x1": x1, "y1": y1, "x2": x2, "y2": y2, "type": rest[0] if rest else "line"} 
                  for x1, y1, x2, y2, *rest in lines]
    vp_json = {"x": int(vp[0]), "y": int(vp[1])} if vp is not None else None

    return {
        "lines": lines_json,
        "vp": vp_json,
        "angle": angle_deg
    }

# ======================================================
@app.callback(
    Output("steering-angle-display", "children"),
    Input("lines-data", "data")
)
def update_steering_angle(data):
    if data is None or data.get("angle") is None:
        return "Lenkwinkel: —"
    else:
        angle = data["angle"]
        #car.drive(max(180-angle, 135), 0)
        return f"Lenkwinkel: {angle:.2f}°"

# ======================================================
app.clientside_callback(
    """
    function(data) {
        const canvas = document.getElementById("vp-canvas");
        const ctx = canvas.getContext("2d");
        ctx.clearRect(0,0,canvas.width,canvas.height);
        if(!data) return;

        data.lines.forEach(line => {
            ctx.beginPath();
            ctx.moveTo(line.x1,line.y1);
            ctx.lineTo(line.x2,line.y2);
            // Mittellinien weiß, alle anderen gelb
            ctx.strokeStyle = (line.type === "mid") ? "white" : "yellow";
            ctx.lineWidth = (line.type === "mid") ? 2 : 1;
            ctx.stroke();
        });

        // Vanishing Point
        if(data.vp){
            ctx.fillStyle = "magenta";
            ctx.beginPath();
            ctx.arc(data.vp.x, data.vp.y, 5, 0, 2*Math.PI);
            ctx.fill();
        }
    }
    """,
    Output("vp-canvas","children"),
    Input("lines-data","data")
)

# ======================================================
if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=8050)
