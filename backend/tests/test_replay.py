from __future__ import annotations

from app.evaluator.counterfactual import run_counterfactual
from app.evaluator.replay_analyzer import export_replay, summarize_replay
from app.game.engine import WerewolfEngine


def test_event_sourcing_replay_export() -> None:
    state = WerewolfEngine().run_full_game()
    replay = export_replay(state)
    summary = summarize_replay(replay)
    assert summary["event_count"] == len(state.events)
    assert summary["trace_count"] == len(state.traces)


def test_counterfactual_replay_returns_delta() -> None:
    result = run_counterfactual("g", "e", {"action_type": "vote"}, simulation_count=10)
    assert result["delta"] > 0

