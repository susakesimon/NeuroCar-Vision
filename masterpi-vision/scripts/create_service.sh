#!/usr/bin/env bash
set -e
SERVICE=/etc/systemd/system/masterpi-vision.service
sudo tee $SERVICE >/dev/null <<'EOF'
[Unit]
Description=MasterPi Vision App
After=network-online.target

[Service]
User=pi
WorkingDirectory=/home/pi/masterpi-vision
ExecStart=/usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now masterpi-vision



