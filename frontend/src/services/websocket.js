const WS_BASE = import.meta.env.VITE_WS_BASE_URL || `ws://${location.host}/api/v1/ws`;

export function connectChannel(channel, { onMessage, onOpen, onClose } = {}) {
  const ws = new WebSocket(`${WS_BASE}/${channel}`);

  ws.addEventListener('open', () => onOpen?.());
  ws.addEventListener('close', () => onClose?.());
  ws.addEventListener('message', (event) => {
    try {
      onMessage?.(JSON.parse(event.data));
    } catch {
      onMessage?.(event.data);
    }
  });

  return {
    send: (data) => ws.send(JSON.stringify(data)),
    close: () => ws.close(),
    socket: ws,
  };
}
