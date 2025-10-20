import numpy as np
import cv2
from detect import detect_color_blocks_order, load_cfg_from_env, evaluate_match


def _make_solid(w, h, bgr):
	img = np.zeros((h, w, 3), dtype=np.uint8)
	img[:] = bgr
	return img


def _concat_lr(images):
	return np.concatenate(images, axis=1)


def test_order_left_to_right_rgb():
	cfg = load_cfg_from_env()
	# Create three colored blocks: red | green | blue
	red = _make_solid(80, 80, (0, 0, 255))
	green = _make_solid(80, 80, (0, 255, 0))
	blue = _make_solid(80, 80, (255, 0, 0))
	frame = _concat_lr([red, green, blue])
	# pad frame to meet min area
	frame = cv2.copyMakeBorder(frame, 200, 200, 200, 200, cv2.BORDER_CONSTANT)
	seen = detect_color_blocks_order(frame, cfg)
	assert seen == ["red", "green", "blue"]


def test_evaluate_match_exact():
	assert evaluate_match(["red","green","blue"], ["red","green","blue"]) is True
	assert evaluate_match(["red","blue","green"], ["red","green","blue"]) is False
	assert evaluate_match([], ["red","green","blue"]) is None



