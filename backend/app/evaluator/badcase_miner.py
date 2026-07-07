from __future__ import annotations

from app.game.state import GameState


def mine_bad_cases(state: GameState) -> list[dict]:
    cases: list[dict] = []
    for trace in state.traces:
        if trace.fallback_used or trace.repair_count:
            cases.append(
                {
                    "type": "agent_repair_or_fallback",
                    "player_id": trace.player_id,
                    "day": trace.day,
                    "phase": trace.phase.value,
                    "reason": trace.legality_result.get("reason", "fallback"),
                }
            )
    if state.winner and state.winner.value == "wolf":
        cases.append(
            {
                "type": "good_team_loss",
                "reason": "wolves reached parity or eliminated side",
                "recommendation": "increase vote consolidation and seer disclosure weight",
            }
        )
    return cases

