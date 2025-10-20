# Raspberry Pi Video Streaming Client

This script captures video from a Raspberry Pi camera and streams it to the web server in real-time.

## Requirements

- Raspberry Pi with camera module or USB camera
- Python 3.6+
- OpenCV
- Socket.IO client

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Make sure your camera is properly connected and detected:
```bash
# For Raspberry Pi camera module
sudo raspi-config
# Enable camera interface

# Test camera
libcamera-hello --list-cameras
```

## Usage

### Basic Usage
```bash
python stream_client.py
```

### Advanced Usage
```bash
# Connect to a different server
python stream_client.py --server http://192.168.1.100:5000

# Use a different camera
python stream_client.py --camera 1

# Adjust frame rate
python stream_client.py --fps 15

# Enable verbose logging
python stream_client.py --verbose
```

### Command Line Options

- `--server`: Server URL (default: http://localhost:5000)
- `--camera`: Camera index (default: 0)
- `--fps`: Frames per second (default: 10)
- `--verbose`: Enable verbose logging

## Troubleshooting

### Camera Issues
- Make sure the camera is properly connected
- Check if the camera is being used by another application
- Try different camera indices (0, 1, 2, etc.)

### Connection Issues
- Verify the server is running and accessible
- Check firewall settings
- Ensure the server URL is correct

### Performance Issues
- Reduce the FPS for better performance on slower networks
- Lower the JPEG quality in the code
- Reduce the frame resolution

## Example Output

```
2024-01-15 10:30:00,123 - INFO - Connecting to server at http://localhost:5000...
2024-01-15 10:30:00,456 - INFO - Connected to server at http://localhost:5000
2024-01-15 10:30:00,789 - INFO - Camera initialized successfully (index: 0)
2024-01-15 10:30:00,790 - INFO - Starting video stream...
2024-01-15 10:30:01,123 - INFO - Connected clients: 1
```



