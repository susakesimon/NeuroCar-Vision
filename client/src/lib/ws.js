import io from 'socket.io-client';
import config from '../config';

export function createSocket() {
  const socket = io(config.SERVER_URL, { autoConnect: true });
  let retries = 0;

  socket.on('disconnect', () => {
    const delay = Math.min(1000 * Math.pow(2, retries++), 10000);
    setTimeout(() => socket.connect(), delay);
  });

  return socket;
}
