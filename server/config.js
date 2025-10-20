const config = {
  PORT: process.env.PORT ? parseInt(process.env.PORT, 10) : 5000,
  CLIENT_ORIGIN: process.env.CLIENT_ORIGIN || 'http://localhost:3000',
  EDGE_INFERENCE_ENABLED: process.env.EDGE_INFERENCE === 'false' ? false : true,
  SERVER_INFERENCE_ENABLED: process.env.SERVER_INFERENCE === 'false' ? false : true,
  DETECTION_TIMEOUT_MS: process.env.DETECTION_TIMEOUT_MS ? parseInt(process.env.DETECTION_TIMEOUT_MS, 10) : 2000,
  MAX_RETRIES: process.env.MAX_RETRIES ? parseInt(process.env.MAX_RETRIES, 10) : 3,
};

module.exports = config;
