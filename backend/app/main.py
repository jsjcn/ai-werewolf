from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api import agents, evolution, games, health, leaderboard, replay
from app.api.store import GAME_STORE
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.game.context_projector import serialize_for_frontend
from app.websocket.manager import ConnectionManager

configure_logging()
settings = get_settings()
manager = ConnectionManager()


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(agents.router)
    app.include_router(games.router)
    app.include_router(evolution.router)
    app.include_router(leaderboard.router)
    app.include_router(replay.router)

    @app.get("/api/self-evaluation")
    def get_self_evaluation() -> dict:
        import json
        from pathlib import Path

        path = Path(__file__).resolve().parents[2] / "eval_reports" / "self_evaluation_report.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return {"overall_status": "NOT_RUN"}

    @app.post("/api/self-evaluation/run")
    def run_self_evaluation() -> dict:
        from app.evaluator.self_evaluator import SelfEvaluator

        return SelfEvaluator(Path(__file__).resolve().parents[2]).run()

    @app.websocket("/ws/games/{game_id}")
    async def game_ws(websocket: WebSocket, game_id: str) -> None:
        await manager.connect(game_id, websocket)
        try:
            state = GAME_STORE.get(game_id)
            if state:
                await websocket.send_json({"type": "snapshot", "data": serialize_for_frontend(state, True)})
            while True:
                await websocket.receive_text()
                state = GAME_STORE.get(game_id)
                if state:
                    await websocket.send_json({"type": "snapshot", "data": serialize_for_frontend(state, True)})
        except WebSocketDisconnect:
            manager.disconnect(game_id, websocket)

    return app


app = create_app()
