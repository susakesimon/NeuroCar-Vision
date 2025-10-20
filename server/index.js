const express = require('express');
const http = require('http');
const socketIo = require('socket.io');
const cors = require('cors');
const path = require('path');
const multer = require('multer');
const config = require('./config');

const app = express();
const server = http.createServer(app);
const io = socketIo(server, {
  cors: {
    origin: config.CLIENT_ORIGIN,
    methods: ["GET", "POST"]
  }
});

const PORT = config.PORT;

// Configuration
const appConfig = {
  edgeInferenceEnabled: config.EDGE_INFERENCE_ENABLED,
  serverInferenceEnabled: config.SERVER_INFERENCE_ENABLED,
  detectionTimeout: config.DETECTION_TIMEOUT_MS,
  maxRetries: config.MAX_RETRIES
};

// In-memory storage for target sequence and detection results
let targetSequence = ['red', 'green', 'blue']; // Default target
let lastDetectionResult = {
  seen: [],
  isMatch: false,
  timestamp: null,
  source: 'none', // 'edge', 'server', or 'none'
  status: 'offline' // 'correct', 'incorrect', 'error', 'offline'
};

// Multer configuration for image uploads
const upload = multer({ 
  storage: multer.memoryStorage(),
  limits: { fileSize: 10 * 1024 * 1024 } // 10MB limit
});

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, '../client/build')));

// Store connected clients
let connectedClients = 0;
let piClient = null; // Track Raspberry Pi client specifically

// Color detection utilities
const colorDetection = {
  detectColors: (imageData) => {
    const colors = ['red', 'green', 'blue'];
    const mockDetection = Math.random() > 0.3 ? colors : [];
    return mockDetection;
  },
  compareSequences: (detected, target) => {
    if (!detected || detected.length === 0) return false;
    if (detected.length !== target.length) return false;
    return detected.every((color, index) => color === target[index]);
  }
};

const updateDetectionResult = (seen, isMatch, source) => {
  const timestamp = new Date().toISOString();
  const status = isMatch ? 'correct' : 'incorrect';
  lastDetectionResult = { seen, isMatch, timestamp, source, status };
  io.emit('detectionResult', lastDetectionResult);
};

io.on('connection', (socket) => {
  connectedClients++;
  io.emit('clientCount', connectedClients);
  socket.emit('detectionResult', lastDetectionResult);
  socket.emit('targetSequence', targetSequence);
  socket.emit('config', appConfig);

  socket.on('videoStream', (data) => {
    socket.broadcast.emit('videoStream', data);
    if (data.fromPi && appConfig.serverInferenceEnabled && !appConfig.edgeInferenceEnabled) {
      processServerInference(data.imageData);
    }
  });

  socket.on('edgeInferenceResult', (data) => {
    if (data.seen && Array.isArray(data.seen)) {
      const isMatch = colorDetection.compareSequences(data.seen, targetSequence);
      updateDetectionResult(data.seen, isMatch, 'edge');
    }
  });

  socket.on('piClient', () => {
    piClient = socket.id;
  });

  socket.on('message', (message) => {
    io.emit('message', { id: socket.id, message: message, timestamp: new Date().toISOString() });
  });

  socket.on('disconnect', () => {
    connectedClients--;
    if (socket.id === piClient) {
      piClient = null;
      updateDetectionResult([], false, 'none');
      lastDetectionResult.status = 'offline';
      io.emit('detectionResult', lastDetectionResult);
    }
    io.emit('clientCount', connectedClients);
  });
});

const processServerInference = (imageData) => {
  try {
    const detected = colorDetection.detectColors(imageData);
    const isMatch = colorDetection.compareSequences(detected, targetSequence);
    updateDetectionResult(detected, isMatch, 'server');
  } catch (error) {
    updateDetectionResult([], false, 'server');
  }
};

// API Routes
app.get('/api/status', (req, res) => {
  res.json({
    status: 'Server is running',
    connectedClients: connectedClients,
    piConnected: piClient !== null,
    lastDetection: lastDetectionResult,
    targetSequence: targetSequence,
    config: appConfig,
    timestamp: new Date().toISOString()
  });
});

app.post('/api/target', (req, res) => {
  try {
    const { sequence } = req.body;
    if (!sequence || !Array.isArray(sequence)) {
      return res.status(400).json({ error: 'Invalid sequence format' });
    }
    const validColors = ['red', 'green', 'blue'];
    const isValid = sequence.every(color => validColors.includes(color));
    if (!isValid) {
      return res.status(400).json({ error: 'Invalid colors. Must be red, green, or blue' });
    }
    targetSequence = sequence;
    io.emit('targetSequence', targetSequence);
    res.json({ success: true, targetSequence: targetSequence });
  } catch (error) {
    res.status(500).json({ error: 'Internal server error' });
  }
});

app.get('/api/target', (req, res) => {
  res.json({ targetSequence: targetSequence });
});

app.post('/api/infer', upload.single('image'), (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ error: 'No image provided' });
    }
    const imageData = req.file.buffer.toString('base64');
    const detected = colorDetection.detectColors(imageData);
    const isMatch = colorDetection.compareSequences(detected, targetSequence);
    updateDetectionResult(detected, isMatch, 'server');
    res.json({ seen: detected, isMatch: isMatch, timestamp: new Date().toISOString(), source: 'server' });
  } catch (error) {
    res.status(500).json({ error: 'Inference failed' });
  }
});

app.get('/api/config', (req, res) => {
  res.json(appConfig);
});

app.post('/api/config', (req, res) => {
  try {
    const { edgeInferenceEnabled, serverInferenceEnabled } = req.body;
    if (typeof edgeInferenceEnabled === 'boolean') {
      appConfig.edgeInferenceEnabled = edgeInferenceEnabled;
    }
    if (typeof serverInferenceEnabled === 'boolean') {
      appConfig.serverInferenceEnabled = serverInferenceEnabled;
    }
    io.emit('config', appConfig);
    res.json({ success: true, config: appConfig });
  } catch (error) {
    res.status(500).json({ error: 'Failed to update configuration' });
  }
});

app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, '../client/build', 'index.html'));
});

server.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
  console.log(`WebSocket server ready for connections`);
});
