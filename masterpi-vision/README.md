# MasterPi Vision: Live Block/Object Checker

A production-ready FastAPI app running on a Raspberry Pi that:
- Streams a live MJPEG preview from the robot camera
- Detects the left→right order of RGB blocks (OpenCV HSV blobs)
- Evaluates match vs target sequence and reports Correct/Incorrect/Error/Offline
- Supports edge inference first with automatic server fallback

## Features
- Edge inference on the Pi (OpenCV HSV)
- Optional server inference fallback via `SERVER_INFER_URL`
- Dark, minimal UI with status pill and live updates
- Configurable via `.env`
- Systemd service for autostart

## Project Structure
```
masterpi-vision/
  README.md
  .env.example
  requirements.txt
  main.py
  detect.py
  templates/
    index.html
  scripts/
    install_pi.sh
    run_dev.sh
    create_service.sh
  tests/
    test_detect.py
    sample_frames/
      (generated in tests if not present)
```

## Quick Start (on Raspberry Pi)
```bash
cd masterpi-vision
cp .env.example .env
bash scripts/install_pi.sh
bash scripts/run_dev.sh
# Open http://<pi-ip>:8000/
```

## Configuration (.env)
See `.env.example` for all options. Common ones:
```
PORT=8000
FRAME_WIDTH=640
FRAME_HEIGHT=480
FPS=30
DETECT_EVERY=2
MIN_AREA=800
SERVER_INFER_URL=
CPU_MAX_LOAD=0.85
```

HSV ranges are also configurable in `.env`.

## Run as a Service
```bash
sudo bash scripts/create_service.sh
```
Service will start on boot and serve at port 8000 by default.

## Definition of Done (Acceptance Tests)
- Live video visible at `http://<pi-ip>:8000/`
- Changing target updates `/api/target` and `/api/status`
- Moving blocks updates status within ~0.5–1.0s
- Camera loss shows Error/Offline within 2s and recovers automatically
- Edge overload triggers server fallback when configured
- `pytest` passes

## Development
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export $(grep -v '^#' .env | xargs) || true
python -m uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --reload
```





