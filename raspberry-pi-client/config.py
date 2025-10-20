"""Centralized configuration for Raspberry Pi client.

Tunables include server URL, camera index, FPS, detection cadence, and HSV ranges.
Override with environment variables where available.
"""
from __future__ import annotations
import os
from dataclasses import dataclass
from typing import Tuple


def _tri(s: str, default: str) -> Tuple[int, int, int]:
	val = os.getenv(s, default)
	parts = [int(p) for p in val.split(',')]
	if len(parts) != 3:
		raise ValueError(f"{s} must be H,S,V triplet")
	return parts[0], parts[1], parts[2]


@dataclass
class PiConfig:
	server_url: str = os.getenv("SERVER_URL", "http://localhost:5000")
	camera_index: int = int(os.getenv("CAMERA_INDEX", "0"))
	fps: int = int(os.getenv("FPS", "10"))
	detect_every: int = int(os.getenv("DETECT_EVERY", "5"))
	min_area: int = int(os.getenv("MIN_AREA", "100"))

	# HSV
	hsv_red_low1: Tuple[int, int, int] = _tri("HSV_RED_LOW1", "0,50,50")
	hsv_red_high1: Tuple[int, int, int] = _tri("HSV_RED_HIGH1", "10,255,255")
	hsv_red_low2: Tuple[int, int, int] = _tri("HSV_RED_LOW2", "170,50,50")
	hsv_red_high2: Tuple[int, int, int] = _tri("HSV_RED_HIGH2", "180,255,255")
	hsv_green_low: Tuple[int, int, int] = _tri("HSV_GREEN_LOW", "40,50,50")
	hsv_green_high: Tuple[int, int, int] = _tri("HSV_GREEN_HIGH", "80,255,255")
	hsv_blue_low: Tuple[int, int, int] = _tri("HSV_BLUE_LOW", "100,50,50")
	hsv_blue_high: Tuple[int, int, int] = _tri("HSV_BLUE_HIGH", "130,255,255")
