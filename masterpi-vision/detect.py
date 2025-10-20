import os
from typing import List, Optional, Dict, Tuple
import numpy as np
import cv2


def parse_hsv_triplet(value: str) -> Tuple[int, int, int]:
	parts = [int(p) for p in value.split(',')]
	if len(parts) != 3:
		raise ValueError("HSV triplet must have three comma-separated ints")
	return parts[0], parts[1], parts[2]


def load_cfg_from_env() -> Dict:
	cfg = {
		"frame_width": int(os.getenv("FRAME_WIDTH", 640)),
		"frame_height": int(os.getenv("FRAME_HEIGHT", 480)),
		"fps": int(os.getenv("FPS", 30)),
		"detect_every": int(os.getenv("DETECT_EVERY", 2)),
		"min_area": int(os.getenv("MIN_AREA", 800)),
	}
	# HSV ranges
	cfg["hsv_red_low1"] = parse_hsv_triplet(os.getenv("HSV_RED_LOW1", "0,120,70"))
	cfg["hsv_red_high1"] = parse_hsv_triplet(os.getenv("HSV_RED_HIGH1", "10,255,255"))
	cfg["hsv_red_low2"] = parse_hsv_triplet(os.getenv("HSV_RED_LOW2", "170,120,70"))
	cfg["hsv_red_high2"] = parse_hsv_triplet(os.getenv("HSV_RED_HIGH2", "180,255,255"))
	cfg["hsv_green_low"] = parse_hsv_triplet(os.getenv("HSV_GREEN_LOW", "40,70,70"))
	cfg["hsv_green_high"] = parse_hsv_triplet(os.getenv("HSV_GREEN_HIGH", "80,255,255"))
	cfg["hsv_blue_low"] = parse_hsv_triplet(os.getenv("HSV_BLUE_LOW", "100,150,70"))
	cfg["hsv_blue_high"] = parse_hsv_triplet(os.getenv("HSV_BLUE_HIGH", "130,255,255"))
	return cfg


def _largest_blob_center(mask: np.ndarray, min_area: int) -> Optional[Tuple[int, int, int, int]]:
	# Find contours and choose largest by area
	contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
	best = None
	best_area = 0
	for cnt in contours:
		x, y, w, h = cv2.boundingRect(cnt)
		area = w * h
		if area > best_area and area >= min_area:
			best_area = area
			best = (x, y, w, h)
	return best


def detect_color_blocks_order(frame_bgr: np.ndarray, cfg: Dict) -> List[str]:
	"""Detect left→right order of color blocks (red, green, blue)."""
	if frame_bgr is None or frame_bgr.size == 0:
		return []
	min_area = int(cfg.get("min_area", 800))
	hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)

	# Build masks
	red_low1 = np.array(cfg["hsv_red_low1"])
	red_high1 = np.array(cfg["hsv_red_high1"])
	red_low2 = np.array(cfg["hsv_red_low2"])
	red_high2 = np.array(cfg["hsv_red_high2"])
	red_mask = cv2.inRange(hsv, red_low1, red_high1) | cv2.inRange(hsv, red_low2, red_high2)
	green_mask = cv2.inRange(hsv, np.array(cfg["hsv_green_low"]), np.array(cfg["hsv_green_high"]))
	blue_mask = cv2.inRange(hsv, np.array(cfg["hsv_blue_low"]), np.array(cfg["hsv_blue_high"]))

	# Largest blobs
	orders: List[Tuple[str, int]] = []
	for color_name, mask in ("red", red_mask), ("green", green_mask), ("blue", blue_mask):
		blob = _largest_blob_center(mask, min_area)
		if blob:
			x, y, w, h = blob
			cx = x + w // 2
			orders.append((color_name, cx))

	# Sort left→right by center x
	orders.sort(key=lambda t: t[1])
	return [c for c, _ in orders]


def evaluate_match(seen: List[str], target: List[str], mode: str = "exact") -> Optional[bool]:
	if not seen:
		return None  # error/unknown
	if mode == "exact":
		return seen == target
	# Future modes could include set-based or partial
	return seen == target



