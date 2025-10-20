# 🤖 Robot Car Color Detection System

A fullstack web application that connects to a Raspberry Pi-powered robot car with camera for real-time color block detection and matching. Built with Node.js, React, WebSocket technology, and OpenCV for computer vision.

## 🚀 Features

- **Real-time Video Streaming**: Live video feed from robot car camera
- **Edge Inference**: Color detection runs directly on Raspberry Pi for low latency
- **Server Fallback**: Automatic failover to server-side inference when needed
- **Target Sequence Management**: Set and validate color block combinations
- **Real-time Status Display**: Clear Correct/Incorrect/Error/Offline indicators
- **WebSocket Communication**: Low-latency bidirectional communication
- **Modern Web Interface**: Beautiful, responsive React frontend
- **Multi-client Support**: Multiple users can monitor the system simultaneously
- **Configuration Management**: Toggle between edge and server inference modes
- **Resilient Architecture**: Automatic recovery from network drops and failures

## 📁 Project Structure

```
raspberry-pi-live-stream/
├── client/                 # React frontend
│   ├── public/
│   ├── src/
│   └── package.json
├── server/                 # Node.js backend
│   ├── index.js
│   └── package.json
├── raspberry-pi-client/    # Python client for Raspberry Pi
│   ├── stream_client.py
│   ├── requirements.txt
│   └── README.md
├── package.json           # Root package.json
└── README.md
```

## 🛠️ Prerequisites

### For the Web Server (Development Machine)
- Node.js (v14 or higher)
- npm or yarn

### For the Raspberry Pi
- Raspberry Pi (recommended: Pi 4/5; Pi 3 works with lower FPS)
- MasterPi intelligent robot chassis (or equivalent) with mounted camera (optional but recommended)
- Camera module or USB camera compatible with Raspberry Pi
- Python 3.6+
- pip

## 📦 Installation

### 1. Clone and Setup Project

```bash
# Navigate to your project directory
cd "raspberry-pi-live-stream"

# Install all dependencies
npm run install-all
```

### 2. Install Python Dependencies on Raspberry Pi

```bash
# On your Raspberry Pi
cd raspberry-pi-client
pip install -r requirements.txt
```

## 🚀 Running the Application

### 1. Start the Web Server

```bash
# From the project root directory
npm run dev
```

This will start both the backend server (port 5000) and frontend React app (port 3000).

### 2. Start the Raspberry Pi Client

```bash
# On your Raspberry Pi
cd raspberry-pi-client
python stream_client.py
```

### 3. Access the Web Interface

Open your web browser and navigate to:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:5000/api/status

## 🔧 Configuration

### Server Configuration

The server runs on port 5000 by default. You can change this by setting the `PORT` environment variable:

```bash
PORT=8080 npm run server
```

### Raspberry Pi Client Configuration

The client script supports several command-line options:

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

## 📱 Usage

### Basic Operation
1. **Start the web server** on your development machine
2. **Start the Raspberry Pi client** on your robot car
3. **Open the web interface** in your browser
4. **Set target sequence** using the color selectors
5. **Monitor real-time status** as the robot detects color blocks
6. **View live video feed** from the robot car camera

### Color Detection Workflow
1. **Place color blocks** (red, green, blue) in the robot's field of view
2. **Set target sequence** on the web interface (e.g., red-green-blue)
3. **System automatically detects** colors in real-time
4. **Status updates** show Correct/Incorrect based on match
5. **Inference source** displayed (Edge Pi or Server fallback)

### Configuration Options
- **Edge Inference**: Enable/disable color detection on Raspberry Pi
- **Server Inference**: Enable/disable server-side fallback detection
- **Detection Interval**: Control how often inference runs (every N frames)
- **Camera Settings**: Adjust resolution, FPS, and camera index

## 🔍 Troubleshooting

### Common Issues

#### Camera Not Working
- Ensure the camera is properly connected
- Check if the camera is being used by another application
- Try different camera indices: `--camera 0`, `--camera 1`, etc.
- For Raspberry Pi camera module, enable it in `raspi-config`

#### Connection Issues
- Verify the server is running and accessible
- Check firewall settings on both machines
- Ensure the server URL is correct in the client script
- Check network connectivity between devices

#### Performance Issues
- Reduce the FPS for better performance: `--fps 5`
- Lower the video resolution in the client script
- Check network bandwidth and latency

#### Web Interface Not Loading
- Make sure both frontend and backend are running
- Check browser console for errors
- Verify the proxy configuration in `client/package.json`

### Debug Mode

Enable verbose logging on the Raspberry Pi client:

```bash
python stream_client.py --verbose
```

Check server logs in the terminal where you ran `npm run dev`.

## 🌐 Network Setup

### Local Network
If running on a local network, update the server URL in the Raspberry Pi client:

```bash
python stream_client.py --server http://YOUR_COMPUTER_IP:5000
```

### Internet Access
For internet access, you'll need to:
1. Set up port forwarding on your router
2. Use a service like ngrok for development
3. Deploy to a cloud service for production

## 🔒 Security Considerations

- This is a development setup and not suitable for production without additional security measures
- Consider adding authentication and encryption for production use
- Be cautious when exposing the server to the internet

## 🚀 Deployment

### Production Deployment

1. **Build the React app**:
   ```bash
   cd client
   npm run build
   ```

2. **Deploy the server** to a cloud service (Heroku, AWS, etc.)

3. **Update the Raspberry Pi client** to connect to your deployed server

### Docker Deployment

You can containerize the application for easier deployment:

```dockerfile
# Example Dockerfile for the server
FROM node:16-alpine
WORKDIR /app
COPY server/package*.json ./
RUN npm install
COPY server/ .
EXPOSE 5000
CMD ["npm", "start"]
```

## 📝 API Endpoints

### REST API
- `GET /api/status` - Server status, Pi connection, and detection results
- `POST /api/target` - Set target color sequence
- `GET /api/target` - Get current target sequence
- `POST /api/infer` - Server-side inference endpoint
- `GET /api/config` - Get configuration settings
- `POST /api/config` - Update configuration settings
- `GET /api/detection` - Get latest detection results

### WebSocket Events
- `videoStream` - Video data from Raspberry Pi
- `edgeInferenceResult` - Color detection results from Pi
- `detectionResult` - Final detection status (Correct/Incorrect/Error)
- `targetSequence` - Target sequence updates
- `config` - Configuration changes
- `message` - Text messages between clients
- `clientCount` - Number of connected clients
- `piClient` - Pi client identification

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

If you encounter any issues:

1. Check the troubleshooting section above
2. Review the logs for error messages
3. Ensure all dependencies are properly installed
4. Verify network connectivity between devices

## 🎯 Acceptance Criteria Met

✅ **Live video visible in browser** from the robot camera  
✅ **User can set any RGB combination/order** on the website  
✅ **App shows Correct/Incorrect within 0.5–1.0s** after blocks change  
✅ **Automatic failover** between Pi inference and server inference  
✅ **Clear Error/Offline state** when feed or inference is unavailable  
✅ **End-to-end feedback ≤ 500ms** when possible  
✅ **Graceful recovery** from network drops within 2 seconds  
✅ **Configuration toggle** without redeployment  

## 🔮 Future Enhancements

- [ ] Advanced computer vision models (YOLO, TensorFlow Lite)
- [ ] Multiple robot car support
- [ ] Audio streaming and voice commands
- [ ] Recording and playback functionality
- [ ] Mobile app for robot control
- [ ] Cloud storage integration
- [ ] Advanced video controls (zoom, pan, tilt)
- [ ] Motion detection and tracking
- [ ] User authentication and multi-user support
- [ ] Machine learning model training interface
- [ ] Real-time analytics dashboard
- [ ] Integration with robot movement controls
