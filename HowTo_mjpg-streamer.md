# HowTo: MJPG-Streamer Installation und Systemd-Service

Dieses HowTo beschreibt, wie du **MJPG-Streamer** auf einem Raspberry Pi oder Linux-System installierst, als **Systemd-Service** einrichtest und den Stream in deiner Dash-App nutzen kannst.

---

## 1. Abhängigkeiten installieren

sudo apt update
sudo apt install -y git build-essential cmake libjpeg8-dev libv4l-dev

---

## 2. MJPG-Streamer herunterladen und kompilieren

git clone https://github.com/jacksonliam/mjpg-streamer.git
cd mjpg-streamer/mjpg-streamer-experimental
make
sudo make install

---

## 3. Systemd-Service erstellen

Erstelle die Service-Datei:

sudo nano /etc/systemd/system/mjpg-streamer.service

Füge folgendes ein:

[Unit]
Description=mjpg-streamer Service
After=network.target

[Service]
ExecStart=/usr/local/bin/mjpg_streamer -i "input_uvc.so -d /dev/video0 -r 640x480 -f 30" -o "output_http.so -w /usr/local/share/mjpg-streamer/www -p 8080"
Restart=always
User=pi
Group=pi

[Install]
WantedBy=multi-user.target

> **Hinweise:**  
> - `/dev/video0` → Pfad zu deiner Kamera  
> - `-r 640x480 -f 30` → Auflösung und FPS anpassen  
> - `User=pi` → deinen Benutzer anpassen  

---

## 4. Service aktivieren und starten

sudo systemctl daemon-reload  
sudo systemctl enable mjpg-streamer  
sudo systemctl start mjpg-streamer  
sudo systemctl status mjpg-streamer

- Der Stream ist dann erreichbar unter:  
  `http://<IP-DEINES-PI>:8080/?action=stream`

---

## 5. Steuerung per Dash-App

- **Starten:**  
sudo systemctl start mjpg-streamer

- **Stoppen:**  
sudo systemctl stop mjpg-streamer

> Dein Dash-App-Code kann die Buttons einfach nutzen, um den Stream zu starten/stoppen.

---

## 6. Optional: Bildrotation

- Wenn das Kamerabild gedreht werden muss, kannst du in Dash CSS verwenden:  

transform: rotate(90deg);  
transform-origin: center center;

- Alternativ: MJPG-Streamer unterstützt Rotation direkt über Filter, z. B. `-i "input_uvc.so ... -rotate 90"` (abhängig von der Version).

---

Ende des HowTo
