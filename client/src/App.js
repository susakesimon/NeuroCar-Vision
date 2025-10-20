import React, { useState, useEffect, useRef } from 'react';
import { createSocket } from './lib/ws';
import cfg from './config';

function App() {
  const [socket, setSocket] = useState(null);
  const [connected, setConnected] = useState(false);
  const [clientCount, setClientCount] = useState(0);
  const [messages, setMessages] = useState([]);
  const [messageInput, setMessageInput] = useState('');
  const [videoStream, setVideoStream] = useState(null);
  const [targetSequence, setTargetSequence] = useState(['red', 'green', 'blue']);
  const [detectionResult, setDetectionResult] = useState({
    seen: [],
    isMatch: false,
    timestamp: null,
    source: 'none',
    status: 'offline'
  });
  const [config, setConfig] = useState({
    edgeInferenceEnabled: true,
    serverInferenceEnabled: true
  });
  const [piConnected, setPiConnected] = useState(false);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);

  useEffect(() => {
    // Initialize socket connection via centralized config
    const newSocket = createSocket();
    setSocket(newSocket);

    // Connection event handlers
    newSocket.on('connect', () => {
      console.log('Connected to server');
      setConnected(true);
    });

    newSocket.on('disconnect', () => {
      console.log('Disconnected from server');
      setConnected(false);
    });

    newSocket.on('clientCount', (count) => {
      setClientCount(count);
    });

    newSocket.on('videoStream', (data) => {
      // Handle incoming video stream data
      if (data && data.imageData) {
        setVideoStream(data.imageData);
        displayVideoFrame(data.imageData);
      }
    });

    newSocket.on('message', (messageData) => {
      setMessages(prev => [...prev, messageData]);
    });

    newSocket.on('targetSequence', (sequence) => {
      setTargetSequence(sequence);
    });

    newSocket.on('detectionResult', (result) => {
      setDetectionResult(result);
    });

    newSocket.on('config', (configData) => {
      setConfig(configData);
    });

    return () => {
      newSocket.close();
    };
  }, []);

  const displayVideoFrame = (imageData) => {
    if (canvasRef.current && imageData) {
      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');
      
      // Create an image from the base64 data
      const img = new Image();
      img.onload = () => {
        canvas.width = img.width;
        canvas.height = img.height;
        ctx.drawImage(img, 0, 0);
      };
      img.src = `data:image/jpeg;base64,${imageData}`;
    }
  };

  const sendMessage = () => {
    if (socket && messageInput.trim()) {
      socket.emit('message', messageInput.trim());
      setMessageInput('');
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      sendMessage();
    }
  };

  const clearMessages = () => {
    setMessages([]);
  };

  const updateTargetSequence = async (newSequence) => {
    // Optimistically update local UI immediately for snappy feedback
    setTargetSequence(newSequence);
    try {
      const response = await fetch('/api/target', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ sequence: newSequence }),
      });
      
      if (response.ok) {
        const result = await response.json();
        console.log('Target sequence updated:', result);
      } else {
        console.error('Failed to update target sequence');
      }
    } catch (error) {
      console.error('Error updating target sequence:', error);
    }
  };

  const updateConfig = async (newConfig) => {
    try {
      const response = await fetch('/api/config', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(newConfig),
      });
      
      if (response.ok) {
        const result = await response.json();
        setConfig(result.config);
      } else {
        console.error('Failed to update config');
      }
    } catch (error) {
      console.error('Error updating config:', error);
    }
  };

  const getStatusColor = () => {
    switch (detectionResult.status) {
      case 'correct': return '#4ade80';
      case 'incorrect': return '#ef4444';
      case 'error': return '#f59e0b';
      case 'offline': return '#6b7280';
      default: return '#6b7280';
    }
  };

  const getStatusText = () => {
    switch (detectionResult.status) {
      case 'correct': return '✅ Correct';
      case 'incorrect': return '❌ Incorrect';
      case 'error': return '⚠️ Error';
      case 'offline': return '🔴 Offline';
      default: return '❓ Unknown';
    }
  };

  return (
    <div className="app">
      <div className="header">
        <h1>🤖 Robot Car Color Detection</h1>
        <p>Real-time color block detection and matching system</p>
      </div>

      <div className="status-bar">
        <div className="status-indicator">
          <div className={`status-dot ${connected ? '' : 'disconnected'}`}></div>
          <span>{connected ? 'Connected' : 'Disconnected'}</span>
        </div>
        <div>
          <strong>Pi Status:</strong> {piConnected ? '🟢 Connected' : '🔴 Disconnected'}
        </div>
        <div>
          <strong>Clients:</strong> {clientCount}
        </div>
        <div>
          <strong>Inference:</strong> {config.edgeInferenceEnabled ? 'Edge' : 'Server'}
        </div>
      </div>

      {/* Main Status Display */}
      <div className="main-status" style={{ backgroundColor: getStatusColor() }}>
        <div className="status-content">
          <div className="status-text">{getStatusText()}</div>
          <div className="status-details">
            <div>Target: [{targetSequence.join(', ')}]</div>
            <div>Seen: [{detectionResult.seen.join(', ') || 'None'}]</div>
            <div>Source: {detectionResult.source}</div>
            {detectionResult.timestamp && (
              <div>Updated: {new Date(detectionResult.timestamp).toLocaleTimeString()}</div>
            )}
          </div>
        </div>
      </div>

      <div className="video-container">
        <div className="video-wrapper">
          {videoStream ? (
            <canvas
              ref={canvasRef}
              className="video-stream"
              style={{ width: '100%', height: '100%' }}
            />
          ) : (
            <div className="no-stream">
              <div>📹</div>
              <div>Waiting for video stream from Raspberry Pi...</div>
              <div style={{ fontSize: '0.9rem', marginTop: '10px', opacity: 0.7 }}>
                Make sure your Raspberry Pi is connected and streaming
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Target Sequence Selector */}
      <div className="target-selector">
        <h3>🎯 Target Sequence</h3>
        <div className="sequence-builder">
          {[0, 1, 2].map((index) => (
            <select
              key={index}
              value={targetSequence[index] || ''}
              onChange={(e) => {
                const newSequence = [...targetSequence];
                newSequence[index] = e.target.value;
                updateTargetSequence(newSequence);
              }}
              className="color-select"
            >
              <option value="">Select color...</option>
              <option value="red">🔴 Red</option>
              <option value="green">🟢 Green</option>
              <option value="blue">🔵 Blue</option>
            </select>
          ))}
        </div>
        <div className="current-target">
          Current Target: [{targetSequence.join(', ')}]
        </div>
      </div>

      {/* Configuration Controls */}
      <div className="config-controls">
        <h3>⚙️ Configuration</h3>
        <div className="config-options">
          <label className="config-option">
            <input
              type="checkbox"
              checked={config.edgeInferenceEnabled}
              onChange={(e) => updateConfig({ 
                ...config, 
                edgeInferenceEnabled: e.target.checked 
              })}
            />
            Edge Inference (Pi)
          </label>
          <label className="config-option">
            <input
              type="checkbox"
              checked={config.serverInferenceEnabled}
              onChange={(e) => updateConfig({ 
                ...config, 
                serverInferenceEnabled: e.target.checked 
              })}
            />
            Server Inference (Fallback)
          </label>
        </div>
      </div>

      <div className="controls">
        <input
          type="text"
          className="message-input"
          placeholder="Type a message..."
          value={messageInput}
          onChange={(e) => setMessageInput(e.target.value)}
          onKeyPress={handleKeyPress}
          disabled={!connected}
        />
        <button
          className="btn"
          onClick={sendMessage}
          disabled={!connected || !messageInput.trim()}
        >
          Send Message
        </button>
        <button
          className="btn"
          onClick={clearMessages}
          disabled={messages.length === 0}
        >
          Clear Messages
        </button>
      </div>

      {messages.length > 0 && (
        <div className="messages">
          <h3 style={{ color: 'white', marginBottom: '15px' }}>Messages</h3>
          {messages.map((msg, index) => (
            <div key={index} className="message">
              <div className="message-header">
                Client {msg.id} • {new Date(msg.timestamp).toLocaleTimeString()}
              </div>
              <div className="message-content">{msg.message}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default App;
