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
> - `-r 640x480 -f 30` → Auflösung und FPS anp
