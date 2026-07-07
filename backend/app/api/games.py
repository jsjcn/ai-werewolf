from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.llm_client import LLMError
from app.evaluator.replay_analyzer import export_replay
from app.evaluator.report_generator import generate_markdown_report
from app.game.actions import AgentAction
from app.game.context_projector import serialize_for_frontend
from app.game.engine import WerewolfEngine
from app.game.state import GameConfig
from app.harness.fallback_stats import get_stats

from .store import GAME_STORE

router = APIRouter(prefix="/api/games", tags=["games"])


class CreateGameRequest(BaseModel):
    seed: int = 20260522
    use_llm: bool = False
    num_players: int = 6
    human_player_ids: list[int] = Field(default_factory=list)


@router.post("")
def create_game(req: CreateGameRequest) -> dict:
    engine = WerewolfEngine(GameConfig(seed=req.seed, use_llm=req.use_llm, num_players=req.num_players))
    state = engine.setup_game(set(req.human_player_ids))
    GAME_STORE[state.game_id] = state
    return serialize_for_frontend(state, reveal_hidden=True)


@router.get("/{game_id}")
def get_game(game_id: str, reveal_hidden: bool = False) -> dict:
    state = _get_state(game_id)
    return serialize_for_frontend(state, reveal_hidden=reveal_hidden)


@router.post("/{game_id}/start")
def start_game(game_id: str) -> dict:
    state = _get_state(game_id)
    state.status = "running"
    return serialize_for_frontend(state, reveal_hidden=True)


@router.post("/{game_id}/step")
def step_game(game_id: str) -> dict:
    state = _get_state(game_id)
    try:
        WerewolfEngine(state.config).step(state)
    except LLMError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"MiMo-V2.5 API 连接失败：{exc}",
        ) from exc
    GAME_STORE[game_id] = state
    return serialize_for_frontend(state, reveal_hidden=True)


@router.post("/{game_id}/auto-run")
def auto_run(game_id: str) -> dict:
    state = _get_state(game_id)
    try:
        finished = WerewolfEngine(state.config).run_full_game(state)
    except LLMError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"MiMo-V2.5 API 连接失败：{exc}",
        ) from exc
    GAME_STORE[game_id] = finished
    return serialize_for_frontend(finished, reveal_hidden=True)


@router.post("/{game_id}/human-action")
def human_action(game_id: str, action: AgentAction) -> dict:
    state = _get_state(game_id)
    state.public_speeches.append(
        {
            "day": state.day,
            "player_id": action.target_player_id,
            "speech": action.speech or action.public_reason,
            "human": True,
        }
    )
    return {"ok": True, "game_id": state.game_id}


@router.get("/{game_id}/events")
def get_events(game_id: str) -> dict:
    state = _get_state(game_id)
    return {"events": [event.model_dump(mode="json") for event in state.events]}


@router.get("/{game_id}/replay")
def get_replay(game_id: str) -> dict:
    return export_replay(_get_state(game_id))


@router.get("/{game_id}/report")
def get_report(game_id: str) -> dict:
    state = _get_state(game_id)
    return {"markdown": generate_markdown_report(state)}


@router.get("/stats/fallback")
def get_fallback_stats() -> dict:
    """获取Fallback拦截统计报告"""
    stats = get_stats()
    return {
        "total_llm_calls": stats.total_llm_calls,
        "total_fallback_used": stats.total_fallback_used,
        "fallback_rate": (stats.total_fallback_used / stats.total_llm_calls * 100) if stats.total_llm_calls > 0 else 0.0,
        "interception_stats": stats.stats,
        "report": stats.get_report(),
    }


def _get_state(game_id: str):
    state = GAME_STORE.get(game_id)
    if not state:
        raise HTTPException(status_code=404, detail="game not found")
    return state
