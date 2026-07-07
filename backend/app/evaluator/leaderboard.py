from __future__ import annotations

import json
from pathlib import Path


def build_leaderboard(entries: list[dict]) -> list[dict]:
    return sorted(entries, key=lambda item: item.get("score", 0.0), reverse=True)


def write_leaderboard(entries: list[dict], path: Path) -> list[dict]:
    board = build_leaderboard(entries)
    path.write_text(json.dumps(board, ensure_ascii=False, indent=2), encoding="utf-8")
    return board

