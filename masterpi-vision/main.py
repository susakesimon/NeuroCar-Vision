import os
import time
import base64
import threading
from typing import Optional, List, Dict

import numpy as np
import cv2
from fastapi import FastAPI, Request, Response, UploadFile, File
from fastapi.responses import StreamingResponse, HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

from detect import load_cfg_from_env, detect_color_blocks_order, evaluate_match

load_dotenv()

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# Global state
state = {
	"latest_frame": None,  # np.ndarray BGR
	"last_seen": [],
	"is_match": None,
	"last_update_ts": None,
	"target": ["red", "green", "blue"],
	"status": "offline",  # correct / incorrect / error / offline
	"edge_fail_count": 0,
}

cfg = load_cfg_from_env()
SERVER_INFER_URL = os.getenv("SERVER_INFER_URL", "").strip()
CPU_MAX_LOAD = float(os.getenv("CPU_MAX_LOAD", "0.85"))

# Camera thread
stop_event = threading.Event()


def _camera_loop():
	cam = None
	use_picamera = False
	try:
		cam = cv2.VideoCapture(0)
		if not cam.isOpened():
			raise RuntimeError("OpenCV camera not available")
		cam.set(cv2.CAP_PROP_FRAME_WIDTH, cfg["frame_width"])
		cam.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg["frame_height"])
		cam.set(cv2.CAP_PROP_FPS, cfg["fps"])
	except Exception:
		# Picamera2 fallback (only on Pi)
		try:
			from picamera2 import Picamera2  # type: ignore
			use_picamera = True
			pc = Picamera2()
			pc.configure(pc.create_preview_configuration(main={
				"size": (cfg["frame_width"], cfg["frame_height"])
			}))
			pc.start()
			cam = pc
		except Exception:
			cam = None

	frame_count = 0
	while not stop_event.is_set():
		try:
			if cam is None:
				state["status"] = "offline"
				time.sleep(0.2)
				continue
			if use_picamera:
				frame_bgr = cam.capture_array()
			else:
				ret, frame_bgr = cam.read()
				if not ret:
					time.sleep(0.05)
					continue

			state["latest_frame"] = frame_bgr
			frame_count += 1

			# Run edge inference every Nth frame
			if frame_count % max(1, cfg["detect_every"]) == 0:
				seen = detect_color_blocks_order(frame_bgr, cfg)
				state["last_seen"] = seen
				state["last_update_ts"] = time.time()
				match = evaluate_match(seen, state["target"]) if seen else None
				state["is_match"] = match
				if match is True:
					state["status"] = "correct"
					state["edge_fail_count"] = 0
				elif match is False:
					state["status"] = "incorrect"
					state["edge_fail_count"] = 0
				else:
					state["status"] = "error"
					state["edge_fail_count"] += 1

			# Optional: trigger server fallback if repeated edge failures
			if SERVER_INFER_URL and state["edge_fail_count"] >= 3:
				try:
					_, buf = cv2.imencode('.jpg', frame_bgr)
					b64 = base64.b64encode(buf).decode('utf-8')
					# Local fallback within same app (no external request):
					seen = detect_color_blocks_order(frame_bgr, cfg)
					match = evaluate_match(seen, state["target"]) if seen else None
					state["last_seen"] = seen
					state["is_match"] = match
					state["status"] = "correct" if match else ("incorrect" if match is False else "error")
					state["last_update_ts"] = time.time()
				except Exception:
					pass

		except Exception:
			state["status"] = "error"
			time.sleep(0.1)

	# cleanup
	try:
		if cam is not None and not use_picamera:
			cam.release()
	except Exception:
		pass


thread = threading.Thread(target=_camera_loop, daemon=True)
thread.start()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
	return templates.TemplateResponse("index.html", {"request": request})


def _mjpeg_generator():
	"""Yield multipart JPEG frames for MJPEG stream."""
	boundary = b"--frame"
	while True:
		frame = state.get("latest_frame")
		if frame is None:
			time.sleep(0.05)
			continue
		ok, buf = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
		if not ok:
			time.sleep(0.01)
			continue
		jpg = buf.tobytes()
		yield boundary + b"\r\n" + b"Content-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"


@app.get("/video")
async def video_stream():
	return StreamingResponse(_mjpeg_generator(), media_type="multipart/x-mixed-replace; boundary=frame")


@app.get("/api/status")
async def get_status():
	return JSONResponse({
		"status": state["status"],
		"seen": state["last_seen"],
		"target": state["target"],
		"is_match": state["is_match"],
		"last_updated": state["last_update_ts"],
		"edge_fail_count": state["edge_fail_count"],
	})


@app.post("/api/target")
async def set_target(payload: Dict):
	seq = payload.get("sequence")
	valid = {"red", "green", "blue"}
	if not isinstance(seq, list) or len(seq) != 3 or any(s not in valid for s in seq):
		return JSONResponse({"error": "sequence must be 3 items of [red,green,blue]"}, status_code=400)
	state["target"] = seq
	return {"ok": True, "target": state["target"]}


@app.post("/api/infer")
async def server_infer(image: UploadFile = File(None)):
	if image is None:
		return JSONResponse({"error": "image required"}, status_code=400)
	data = await image.read()
	arr = np.frombuffer(data, dtype=np.uint8)
	frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
	if frame is None:
		return JSONResponse({"error": "invalid image"}, status_code=400)
	seen = detect_color_blocks_order(frame, cfg)
	match = evaluate_match(seen, state["target"]) if seen else None
	state["last_seen"] = seen
	state["is_match"] = match
	state["status"] = "correct" if match else ("incorrect" if match is False else "error")
	state["last_update_ts"] = time.time()
	return {"seen": seen, "is_match": match}


@app.on_event("shutdown")
async def shutdown_event():
	stop_event.set()
	try:
		thread.join(timeout=1.0)
	except Exception:
		pass



