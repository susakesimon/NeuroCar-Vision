#!/usr/bin/env bash
set -e
sudo apt update
sudo apt install -y python3-pip python3-opencv python3-picamera2
pip3 install -U fastapi uvicorn[standard] jinja2 numpy python-dotenv opencv-python



