from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.evaluator.replay_analyzer import export_replay  # noqa: E402
from app.evaluator.report_generator import write_report  # noqa: E402
from app.game.engine import WerewolfEngine  # noqa: E402
from app.game.state import GameConfig  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20260522)
    parser.add_argument("--players", type=int, default=6, choices=[6, 9])
    parser.add_argument("--use-llm", action="store_true")
    args = parser.parse_args()

    state = WerewolfEngine(GameConfig(seed=args.seed, use_llm=args.use_llm, num_players=args.players)).run_full_game()
    replay = export_replay(state)
    log_path = PROJECT_ROOT / "match_logs" / "demo_game.json"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(replay, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path = PROJECT_ROOT / "eval_reports" / "demo_report.md"
    metrics = write_report(state, report_path, PROJECT_ROOT / "eval_reports" / "demo_report.json")
    print(
        json.dumps(
            {
                "game_id": state.game_id,
                "winner": state.winner.value if state.winner else None,
                "rounds": state.rounds,
                "log_path": str(log_path),
                "report_path": str(report_path),
                "fallback_rate": metrics["fallback_rate"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
