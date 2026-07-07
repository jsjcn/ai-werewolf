from __future__ import annotations

from pathlib import Path

from app.evolution.ab_test import run_ab_test
from app.evolution.tournament import TournamentRunner
from app.evolution.version_manager import VersionManager


def test_tournament_runs_multiple_games() -> None:
    states, metrics = TournamentRunner().run(games=2)
    assert len(states) == 2
    assert metrics["games_played"] == 2


def test_version_manager_lists_baseline() -> None:
    root = Path(__file__).resolve().parents[2]
    manager = VersionManager(root)
    manager.ensure_baseline()
    versions = manager.list_versions()
    assert any(item["version"] == "v0_baseline" for item in versions)


def test_ab_test_has_promote_or_rollback_decision() -> None:
    result = run_ab_test(games=2)
    assert "promoted" in result

