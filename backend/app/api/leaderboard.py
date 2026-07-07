from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])


@router.get("")
def leaderboard() -> list[dict]:
    path = Path(__file__).resolve().parents[3] / "leaderboard.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return []

