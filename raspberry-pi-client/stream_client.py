#!/usr/bin/env python3
"""
Raspberry Pi Live Video Streaming Client with Edge Inference
This script captures video from the Raspberry Pi camera, performs color detection,
and streams both video and detection results to the web server.
"""

import cv2
import socketio
import base64
import time
import json
import argparse
from datetime import datetime
import logging
import numpy as np
from collections import deque
from typing import List, Optional
from dataclasses import dataclass
from config import PiConfig

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class DetectionResult:
    """Structured detection result for downstream consumers.

    Attributes:
        seen: color sequence detected from left→right.
        timestamp: ISO-8601 timestamp of when detection was computed.
    """
    seen: List[str]
    timestamp: str


class VideoStreamClient:
    def __init__(self, server_url='http://localhost:5000', camera_index=0, fps=10, enable_edge_inference=True):
        """
        Initialize the video streaming client with edge inference capabilities
        
        Args:
            server_url (str): URL of the web server
            camera_index (int): Camera index (0 for default camera)
            fps (int): Frames per second for streaming
            enable_edge_inference (bool): Enable edge inference on Pi
        """
        self.server_url = server_url
        self.camera_index = camera_index
        self.fps = fps
        self.frame_delay = 1.0 / fps
        self.enable_edge_inference = enable_edge_inference
        self.cfg = PiConfig()
        
        # Initialize socket.io client
        self.sio = socketio.Client()
        self.setup_socket_events()
        
        # Initialize camera
        self.camera = None
        self.streaming = False
        
        # Color detection parameters
        self.target_sequence = ['red', 'green', 'blue']
        self.detection_interval = 5  # Process every 5th frame for inference
        self.frame_count = 0
        
        # Color detection regions (will be set based on camera resolution)
        self.detection_regions = []
        self.setup_detection_regions()
        
        # HSV color ranges for detection
        self.color_ranges = {
            'red': [
                (np.array(self.cfg.hsv_red_low1), np.array(self.cfg.hsv_red_high1)),
                (np.array(self.cfg.hsv_red_low2), np.array(self.cfg.hsv_red_high2))
            ],
            'green': [(np.array(self.cfg.hsv_green_low), np.array(self.cfg.hsv_green_high))],
            'blue': [(np.array(self.cfg.hsv_blue_low), np.array(self.cfg.hsv_blue_high))]
        }
        
    def setup_detection_regions(self):
        """Set up detection regions for color blocks"""
        # These will be updated when camera is initialized
        # Assuming 640x480 resolution, create 3 horizontal regions
        self.detection_regions = [
            {'name': 'left', 'x': 50, 'y': 200, 'w': 150, 'h': 80},
            {'name': 'center', 'x': 245, 'y': 200, 'w': 150, 'h': 80},
            {'name': 'right', 'x': 440, 'y': 200, 'w': 150, 'h': 80}
        ]
    
    def setup_socket_events(self):
        """Set up socket.io event handlers"""
        
        @self.sio.event
        def connect():
            logger.info(f"Connected to server at {self.server_url}")
            # Identify as Pi client
            self.sio.emit('piClient')
            
        @self.sio.event
        def disconnect():
            logger.info("Disconnected from server")
            
        @self.sio.event
        def message(data):
            logger.info(f"Received message: {data}")
            
        @self.sio.event
        def clientCount(count):
            logger.info(f"Connected clients: {count}")
            
        @self.sio.event
        def targetSequence(sequence):
            logger.info(f"Target sequence updated: {sequence}")
            self.target_sequence = sequence
    
    def initialize_camera(self):
        """Initialize the camera"""
        try:
            # Try to initialize camera
            self.camera = cv2.VideoCapture(self.camera_index)
            
            if not self.camera.isOpened():
                raise Exception(f"Could not open camera {self.camera_index}")
            
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.camera.set(cv2.CAP_PROP_FPS, self.fps)
            
            # Update detection regions based on actual resolution
            width = int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
            self.update_detection_regions(width, height)
            
            logger.info(f"Camera initialized successfully (index: {self.camera_index}, {width}x{height})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize camera: {e}")
            return False
    
    def update_detection_regions(self, width, height):
        """Update detection regions based on camera resolution"""
        region_width = width // 4
        region_height = height // 6
        start_y = height // 2 - region_height // 2
        
        self.detection_regions = [
            {'name': 'left', 'x': width // 8, 'y': start_y, 'w': region_width, 'h': region_height},
            {'name': 'center', 'x': width // 2 - region_width // 2, 'y': start_y, 'w': region_width, 'h': region_height},
            {'name': 'right', 'x': width - width // 8 - region_width, 'y': start_y, 'w': region_width, 'h': region_height}
        ]
    
    def detect_colors_in_frame(self, frame):
        """Detect colors in the current frame using edge inference"""
        try:
            # Convert to HSV for better color detection
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            detected_colors = []
            
            for region in self.detection_regions:
                # Extract region
                x, y, w, h = region['x'], region['y'], region['w'], region['h']
                region_hsv = hsv[y:y+h, x:x+w]
                
                # Find dominant color in region
                dominant_color = self.find_dominant_color(region_hsv)
                if dominant_color:
                    detected_colors.append(dominant_color)
                else:
                    detected_colors.append(None)
            
            # Filter out None values and return sequence
            return [color for color in detected_colors if color is not None]
            
        except Exception as e:
            logger.error(f"Color detection error: {e}")
            return []
    
    def find_dominant_color(self, region_hsv):
        """Find the dominant color in a region"""
        try:
            color_scores = {}
            
            for color_name, ranges in self.color_ranges.items():
                total_pixels = 0
                for lower, upper in ranges:
                    mask = cv2.inRange(region_hsv, lower, upper)
                    total_pixels += cv2.countNonZero(mask)
                color_scores[color_name] = total_pixels
            
            # Find color with highest score
            if color_scores:
                dominant_color = max(color_scores, key=color_scores.get)
                # Only return if score is above threshold
                if color_scores[dominant_color] > 100:  # Minimum pixel threshold
                    return dominant_color
            
            return None
            
        except Exception as e:
            logger.error(f"Error finding dominant color: {e}")
            return None
    
    def capture_and_stream(self):
        """Capture video frames and stream them to the server with edge inference"""
        if not self.camera:
            logger.error("Camera not initialized")
            return
            
        self.streaming = True
        logger.info("Starting video stream with edge inference...")
        
        try:
            while self.streaming and self.sio.connected:
                start_time = time.time()
                
                # Capture frame
                ret, frame = self.camera.read()
                if not ret:
                    logger.warning("Failed to capture frame")
                    continue
                
                # Resize frame for better performance
                frame = cv2.resize(frame, (640, 480))
                
                # Encode frame as JPEG
                encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 80]
                _, buffer = cv2.imencode('.jpg', frame, encode_param)
                
                # Convert to base64
                image_data = base64.b64encode(buffer).decode('utf-8')
                
                # Send video stream to server
                self.sio.emit('videoStream', {
                    'imageData': image_data,
                    'timestamp': datetime.now().isoformat(),
                    'frameSize': frame.shape,
                    'fromPi': True
                })
                
                # Perform edge inference every N frames
                self.frame_count += 1
                if self.enable_edge_inference and self.frame_count % self.detection_interval == 0:
                    detected_colors = self.detect_colors_in_frame(frame)
                    
                    if detected_colors:
                        # Send inference result to server
                        result = DetectionResult(
                            seen=detected_colors,
                            timestamp=datetime.now().isoformat()
                        )
                        self.sio.emit('edgeInferenceResult', {
                            'seen': result.seen,
                            'timestamp': result.timestamp,
                            'frameCount': self.frame_count
                        })
                        
                        logger.info(f"Edge inference result: {detected_colors}")
                
                # Control frame rate
                elapsed = time.time() - start_time
                sleep_time = max(0, self.frame_delay - elapsed)
                time.sleep(sleep_time)
                
        except KeyboardInterrupt:
            logger.info("Streaming interrupted by user")
        except Exception as e:
            logger.error(f"Error during streaming: {e}")
        finally:
            self.stop_streaming()
    
    def stop_streaming(self):
        """Stop the video stream"""
        self.streaming = False
        if self.camera:
            self.camera.release()
            logger.info("Camera released")
    
    def connect_and_stream(self):
        """Connect to server and start streaming"""
        try:
            # Connect to server
            logger.info(f"Connecting to server at {self.server_url}...")
            self.sio.connect(self.server_url)
            
            # Initialize camera
            if not self.initialize_camera():
                return False
            
            # Start streaming
            self.capture_and_stream()
            
        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        self.stop_streaming()
        if self.sio.connected:
            self.sio.disconnect()
        logger.info("Cleanup completed")

def main():
    parser = argparse.ArgumentParser(description='Raspberry Pi Video Streaming Client with Edge Inference')
    parser.add_argument('--server', default='http://localhost:5000', 
                       help='Server URL (default: http://localhost:5000)')
    parser.add_argument('--camera', type=int, default=0, 
                       help='Camera index (default: 0)')
    parser.add_argument('--fps', type=int, default=10, 
                       help='Frames per second (default: 10)')
    parser.add_argument('--no-edge-inference', action='store_true',
                       help='Disable edge inference on Pi')
    parser.add_argument('--detection-interval', type=int, default=5,
                       help='Process every Nth frame for inference (default: 5)')
    parser.add_argument('--verbose', action='store_true', 
                       help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Create and run client
    client = VideoStreamClient(
        server_url=args.server,
        camera_index=args.camera,
        fps=args.fps,
        enable_edge_inference=not args.no_edge_inference
    )
    
    # Set detection interval
    client.detection_interval = args.detection_interval
    
    try:
        client.connect_and_stream()
    except KeyboardInterrupt:
        logger.info("Client stopped by user")
    except Exception as e:
        logger.error(f"Client error: {e}")

if __name__ == "__main__":
    main()
