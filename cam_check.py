import requests
import cv2
import numpy as np

# --- Stream und Fahrzeugparameter ---
stream_url = "http://192.168.0.44:8080/?action=stream"
l = 0.2          # Radstand in Meter
s = 0.004        # Meter pro Pixel für Lookahead

r = requests.get(stream_url, stream=True)
buf = b""

for chunk in r.iter_content(chunk_size=1024):
    buf += chunk
    a = buf.find(b'\xff\xd8')
    b = buf.find(b'\xff\xd9')
    if a != -1 and b != -1 and b > a:
        jpg = buf[a:b+2]
        buf = buf[b+2:]
        img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
        if img is not None:
            h, w = img.shape[:2]
            print(f"Breite: {w}, Höhe: {h}")

            # Hauptpunkt
            cx = w / 2
            cy = h / 2
            fx = (w / 2) / np.tan(np.deg2rad(62 / 2))
            print(f"fx: {round(fx,1)} px, cx: {cx}, cy: {cy}")
            print(f"Skalierungsfaktor für Lookahead: {s} m/px")
            print(f"L_max: {h*s} [m]\n")

            # =======================
            # Tabelle 1: Variation u_vp_x
            # =======================
            u_vp_list = [280, 300, 320, 340, 360]
            u_vp_y_const = 200  # VP vertikal konstant

            print("=== Tabelle 1: Variation u_vp_x, u_vp_y =", u_vp_y_const, "===")
            print("u_vp_x | u_vp_x/cx | u_vp_y | u_vp_y/cy | Δu | Δv | psi [deg] | L [m] | R [m] | delta [deg]")
            print("------------------------------------------------------------------------------------------------")
            for u_vp_x in u_vp_list:
                delta_u = u_vp_x - cx
                delta_v = cy - u_vp_y_const

                rel_x = u_vp_x / cx
                rel_y = u_vp_y_const / cy

                # ψ berechnen, Delta_v = 0 abfangen
                if delta_v == 0:
                    psi = np.sign(delta_u) * np.pi/2
                else:
                    psi = np.arctan(delta_u / delta_v)

                L = (h - u_vp_y_const) * s

                if abs(psi) < 1e-6:
                    R = 1e6
                    delta = 0
                else:
                    R = L / np.tan(psi)
                    delta = np.arctan(l / R)

                print(f"{u_vp_x:6} | {rel_x:10.3f} | {u_vp_y_const:6} | {rel_y:10.3f} | {delta_u:3} | {delta_v:3} | {np.degrees(psi):8.3f} | {L:5.2f} | {R:6.2f} | {np.degrees(delta):8.3f}")

            # =======================
            # Tabelle 2: Variation u_vp_y
            # =======================
            u_vp_x_const = 300
            u_vp_y_list = [180, 200, 220, 240, 260]

            print("\n=== Tabelle 2: Variation u_vp_y, u_vp_x =", u_vp_x_const, "===")
            print("u_vp_x | u_vp_x/cx | u_vp_y | u_vp_y/cy | Δu | Δv | psi [deg] | L [m] | R [m] | delta [deg]")
            print("------------------------------------------------------------------------------------------------")
            for u_vp_y in u_vp_y_list:
                delta_u = u_vp_x_const - cx
                delta_v = cy - u_vp_y

                rel_x = u_vp_x_const / cx
                rel_y = u_vp_y / cy

                if delta_v == 0:
                    psi = np.sign(delta_u) * np.pi/2
                else:
                    psi = np.arctan(delta_u / delta_v)

                L = (h - u_vp_y) * s

                if abs(psi) < 1e-6:
                    R = 1e6
                    delta = 0
                else:
                    R = L / np.tan(psi)
                    delta = np.arctan(l / R)

                print(f"{u_vp_x_const:6} | {rel_x:10.3f} | {u_vp_y:6} | {rel_y:10.3f} | {delta_u:3} | {delta_v:3} | {np.degrees(psi):8.3f} | {L:5.2f} | {R:6.2f} | {np.degrees(delta):8.3f}")
            break