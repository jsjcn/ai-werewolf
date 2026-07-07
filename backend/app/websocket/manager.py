from __future__ import annotations

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self.active: dict[str, list[WebSocket]] = {}

    async def connect(self, game_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active.setdefault(game_id, []).append(websocket)

    def disconnect(self, game_id: str, websocket: WebSocket) -> None:
        if game_id in self.active and websocket in self.active[game_id]:
            self.active[game_id].remove(websocket)

    async def broadcast(self, game_id: str, message: dict) -> None:
        for websocket in list(self.active.get(game_id, [])):
            await websocket.send_json(message)

