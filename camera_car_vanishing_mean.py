import cv2
import numpy as np
import urllib.request
import matplotlib.pyplot as plt

# --- Hilfsfunktion: Bild von URL laden ---
def get_image_from_url(url):
    """Lädt ein Bild von einer URL und gibt es als OpenCV-BGR-Array zurück."""
    with urllib.request.urlopen(url) as u:
        s = u.read()
    arr = np.asarray(bytearray(s), dtype=np.uint8)
    img = cv2.imdecode(arr, -1)  # Bild decodieren
    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)  # RGB -> BGR für OpenCV
    return img

# Beispielbild laden
img = get_image_from_url('https://static.toiimg.com/photo/69928969/cobble.jpg')

# --- Kanten erkennen (Canny) ---
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
edges = cv2.Canny(gray, 200, 700)

# --- Hough-Linien (gerade Linien) finden ---
lines = cv2.HoughLines(edges, 1, np.pi / 180, 100)

# Bild kopieren, um Linien zu zeichnen
img_lines = img.copy()

# Jede Linie aus Hough zeichnen
for line in lines:
    rho, theta = line[0]
    a = np.cos(theta)
    b = np.sin(theta)
    x0 = a * rho
    y0 = b * rho
    # Extrem lange Geradepunkte berechnen
    x1 = int(x0 + 10000 * (-b))
    y1 = int(y0 + 10000 * (a))
    x2 = int(x0 - 10000 * (-b))
    y2 = int(y0 - 10000 * (a))
    cv2.line(img_lines, (x1, y1), (x2, y2), (0, 255, 0), 2)

# Zeige das Ergebnis mit Matplotlib
plt.figure(figsize=(10, 6))
plt.imshow(cv2.cvtColor(img_lines, cv2.COLOR_BGR2RGB))
plt.title("Hough-Linien")
plt.axis("off")
plt.show()

# --- Segment-Schnittpunkte berechnen ---
segments = []
for line in lines:
    rho, theta = line[0]
    # Linie ausschließen, wenn sie nahe vertikal ist (optional)
    if abs(theta - np.pi / 90) < np.pi / 9:
        continue
    a = np.cos(theta)
    b = np.sin(theta)
    x0 = a * rho
    y0 = b * rho
    x1 = int(x0 + 10000 * (-b))
    y1 = int(y0 + 10000 * (a))
    x2 = int(x0 - 10000 * (-b))
    y2 = int(y0 - 10000 * (a))
    segments.append((np.array((x1, y1)), np.array((x2, y2))))

# Funktion um senkrechte Projektion einer Vektor-Differenz zu bilden
def perp(a):
    b = np.empty_like(a)
    b[0] = -a[1]
    b[1] = a[0]
    return b

# Schnittpunkt zweier Segmente
def seg_intersect(s1, s2):
    da = s1[0] - s1[1]
    db = s2[0] - s2[1]
    dp = s1[0] - s2[0]
    dap = perp(da)
    denom = np.dot(dap, db)
    num = np.dot(dap, dp)
    return (num / denom.astype(float)) * db + s2[0]

# Alle Schnittpunkte berechnen
intersections = np.empty((len(segments), len(segments), 2))
intersections[:] = np.nan
for i, s1 in enumerate(segments):
    for j, s2 in enumerate(segments[i:], start=i):
        if i != j:
            intersections[i, j] = seg_intersect(s1, s2)

# NaN rausfiltern und in Liste umwandeln
intersections = intersections[~np.isnan(intersections)]
intersections = intersections.reshape((int(len(intersections) / 2), 2)).astype(np.int16)

# --- Mittelwert-Schnittpunkt = geschätzter Vanishing Point ---
vp_hat = np.mean(intersections, axis=0).astype(np.int16)

# Schnittpunkte und Vanishing Point visualisieren
img_points = img.copy()
for p in intersections:
    cv2.circle(img_points, (p[0], p[1]), 20, (255, 0, 0), 5)  # blau: alle Schnittpunkte

cv2.circle(img_points, (vp_hat[0], vp_hat[1]), 20, (0, 255, 0), 5)  # grün: VP

plt.figure(figsize=(10, 6))
plt.imshow(cv2.cvtColor(img_points, cv2.COLOR_BGR2RGB))
plt.title(f"Intersections und geschätzter VP: {vp_hat.tolist()}")
plt.axis("off")
plt.show()

print("Estimated vanishing point coordinates:", vp_hat)
