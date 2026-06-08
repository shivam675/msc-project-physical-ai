export function connectSimulationSocket(onEvent) {
  const protocol = window.location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${protocol}://${window.location.host}/ws/sim`);
  socket.onmessage = (message) => {
    try {
      onEvent(JSON.parse(message.data));
    } catch {
      onEvent({ type: "client_error", message: "Could not parse WebSocket event" });
    }
  };
  return socket;
}

