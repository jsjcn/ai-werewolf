from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter

from app.evaluator.leaderboard import write_leaderboard
from app.evolution.ab_test import run_ab_test
from app.evolution.evolver_agent import EvolverAgent
from app.evolution.tournament import TournamentRunner
from app.evolution.version_manager import VersionManager

router = APIRouter(prefix="/api/evolution", tags=["evolution"])

PROJECT_ROOT = Path(__file__).resolve().parents[3]


@router.post("/run")
def run_evolution(payload: dict | None = None) -> dict:
    payload = payload or {}
    games = int(payload.get("games", 20))
    manager = VersionManager(PROJECT_ROOT)
    manager.ensure_baseline()
    states, baseline_metrics = TournamentRunner().run(games=games)
    configs = EvolverAgent(PROJECT_ROOT / "backend" / "app" / "strategy").evolve(states)
    version = manager.create_version("v0_baseline", configs, baseline_metrics)
    ab = run_ab_test(
        games=max(2, min(games, 20)),
        baseline_version="v0_baseline",
        candidate_version=version,
    )
    if ab["promoted"]:
        manager.promote(version)
    else:
        manager.rollback(version)
    board = write_leaderboard(
        [
            {"strategy_version": "v0_baseline", **ab["baseline"]},
            {"strategy_version": version, **ab["candidate"]},
        ],
        PROJECT_ROOT / "leaderboard.json",
    )
    report = {
        "version": version,
        "ab_test": ab,
        "leaderboard": board,
    }
    out = PROJECT_ROOT / "eval_reports" / "evolution_summary.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (PROJECT_ROOT / "eval_reports" / "evolution_summary.md").write_text(
        "# Evolution Summary\n\n"
        f"- New version: `{version}`\n"
        f"- Promoted: `{ab['promoted']}`\n"
        f"- Reason: {ab['reason']}\n",
        encoding="utf-8",
    )
    return report


@router.get("/versions")
def versions() -> list[dict]:
    return VersionManager(PROJECT_ROOT).list_versions()


@router.get("/versions/{version_id}")
def get_version(version_id: str) -> dict:
    manager = VersionManager(PROJECT_ROOT)
    return next((item for item in manager.list_versions() if item.get("version") == version_id), {})


@router.post("/promote/{version_id}")
def promote(version_id: str) -> dict:
    VersionManager(PROJECT_ROOT).promote(version_id)
    return {"ok": True, "version": version_id}


@router.post("/rollback/{version_id}")
def rollback(version_id: str) -> dict:
    VersionManager(PROJECT_ROOT).rollback(version_id)
    return {"ok": True, "version": version_id}
