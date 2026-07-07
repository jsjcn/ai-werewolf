from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.evaluator.counterfactual import run_counterfactual

from .store import GAME_STORE

router = APIRouter(tags=["replay"])


@router.get("/api/reports/{game_id}")
def report_alias(game_id: str) -> dict:
    state = GAME_STORE.get(game_id)
    if not state:
        raise HTTPException(status_code=404, detail="game not found")
    from app.evaluator.report_generator import generate_markdown_report

    return {"markdown": generate_markdown_report(state)}


@router.post("/api/counterfactual")
def counterfactual(payload: dict) -> dict:
    return run_counterfactual(
        game_id=payload.get("game_id", "unknown"),
        event_id=payload.get("event_id", "unknown"),
        alternative_action=payload.get("alternative_action", {}),
        simulation_count=int(payload.get("simulation_count", 10)),
    )

