from __future__ import annotations

from app.main import create_app
from fastapi.testclient import TestClient


def test_api_create_autorun_and_websocket_snapshot() -> None:
    client = TestClient(create_app())
    created = client.post("/api/games", json={"seed": 123, "use_llm": False}).json()
    game_id = created["game_id"]
    finished = client.post(f"/api/games/{game_id}/auto-run").json()
    assert finished["status"] == "finished"
    with client.websocket_connect(f"/ws/games/{game_id}") as websocket:
        snapshot = websocket.receive_json()
    assert snapshot["type"] == "snapshot"
    assert snapshot["data"]["game_id"] == game_id

