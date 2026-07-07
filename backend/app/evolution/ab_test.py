from __future__ import annotations

from .tournament import TournamentRunner


def run_ab_test(
    games: int = 20,
    baseline_version: str = "v0_baseline",
    candidate_version: str = "v0_baseline",
) -> dict:
    runner = TournamentRunner()
    _, baseline = runner.run(games=games, strategy_version=baseline_version)
    _, candidate = runner.run(games=games, seed=20260601, strategy_version=candidate_version)
    promoted = candidate["fallback_rate"] <= baseline["fallback_rate"]
    return {
        "baseline": baseline,
        "candidate": candidate,
        "promoted": promoted,
        "reason": "candidate lowered fallback rate" if promoted else "candidate did not improve safety metrics",
    }
