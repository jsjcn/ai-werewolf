from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.evaluator.leaderboard import write_leaderboard  # noqa: E402
from app.evolution.ab_test import run_ab_test  # noqa: E402
from app.evolution.evolver_agent import EvolverAgent  # noqa: E402
from app.evolution.tournament import TournamentRunner  # noqa: E402
from app.evolution.version_manager import VersionManager  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=20)
    parser.add_argument("--generations", type=int, default=1)
    args = parser.parse_args()
    games = 4 if os.getenv("FAST_EVAL", "").lower() == "true" else args.games

    manager = VersionManager(PROJECT_ROOT)
    manager.ensure_baseline()
    latest_version = "v0_baseline"
    report: dict = {}
    for _ in range(args.generations):
        states, baseline_metrics = TournamentRunner().run(games=games)
        configs = EvolverAgent(PROJECT_ROOT / "backend" / "app" / "strategy").evolve(
            states, parent_version=latest_version
        )
        latest_version = manager.create_version(latest_version, configs, baseline_metrics)
        ab = run_ab_test(games=games, baseline_version="v0_baseline", candidate_version=latest_version)
        if ab["promoted"]:
            manager.promote(latest_version)
        else:
            manager.rollback(latest_version)
        board = write_leaderboard(
            [
                {"strategy_version": "v0_baseline", **ab["baseline"]},
                {"strategy_version": latest_version, **ab["candidate"]},
            ],
            PROJECT_ROOT / "leaderboard.json",
        )
        report = {
            "generated_version": latest_version,
            "games_per_round": games,
            "ab_test": ab,
            "leaderboard": board,
            "versions": manager.list_versions(),
        }

    out_json = PROJECT_ROOT / "eval_reports" / "evolution_summary.json"
    out_md = PROJECT_ROOT / "eval_reports" / "evolution_summary.md"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    out_md.write_text(
        "# Evolution Summary\n\n"
        f"- Generated version: `{report.get('generated_version')}`\n"
        f"- Games per round: `{report.get('games_per_round')}`\n"
        f"- Promoted: `{report.get('ab_test', {}).get('promoted')}`\n"
        f"- Reason: {report.get('ab_test', {}).get('reason')}\n"
        f"- Leaderboard: `leaderboard.json`\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
