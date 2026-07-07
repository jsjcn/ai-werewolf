import type { GameSnapshot } from "./client";

export function connectGameSocket(gameId: string, onSnapshot: (snapshot: GameSnapshot) => void): WebSocket {
  const base = (import.meta.env.VITE_WS_URL ?? "ws://localhost:8000").replace(/\/$/, "");
  const socket = new WebSocket(`${base}/ws/games/${gameId}`);
  socket.onmessage = (event) => {
    const payload = JSON.parse(event.data);
    if (payload.type === "snapshot") {
      onSnapshot(payload.data);
    }
  };
  return socket;
}

