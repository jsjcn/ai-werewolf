from __future__ import annotations

import json
from pathlib import Path

from app.evaluator.metrics import compute_metrics
from app.game.state import GameState


def generate_markdown_report(state: GameState) -> str:
    metrics = compute_metrics(state)
    deaths = [
        f"- Day {event.day}: P{event.target_id} died by {event.public_payload.get('reason')}"
        for event in state.events
        if event.event_type.value == "player_died"
    ]
    speeches = [
        f"- Day {item['day']} P{item['player_id']}: {item['speech']}"
        for item in state.public_speeches[:20]
    ]
    votes = [
        f"- Day {item['day']} P{item['voter_id']} -> P{item.get('target_id')}"
        for item in state.public_votes[:40]
    ]
    return "\n".join(
        [
            "# AI Werewolf Game Report",
            "",
            "## Summary",
            f"- Game ID: `{state.game_id}`",
            f"- Winner: `{metrics['winner']}`",
            f"- Reason: `{metrics['winner_reason']}`",
            f"- Rounds: `{state.rounds}`",
            "",
            "## Key Deaths",
            *(deaths or ["- No deaths recorded."]),
            "",
            "## Key Speeches",
            *(speeches or ["- No speeches recorded."]),
            "",
            "## Vote Graph",
            *(votes or ["- No votes recorded."]),
            "",
            "## Metrics",
            "```json",
            json.dumps(metrics, ensure_ascii=False, indent=2),
            "```",
            "",
            "## Counterfactual Replay",
            "- Suggested check: rerun from the first exile with an alternative vote target.",
            "",
            "## Next Strategy Suggestions",
            "- Wolves should vary public pressure to avoid aligned exposure.",
            "- Good team should consolidate votes earlier around checked information.",
        ]
    )


def write_report(state: GameState, markdown_path: Path, json_path: Path | None = None) -> dict:
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown = generate_markdown_report(state)
    markdown_path.write_text(markdown, encoding="utf-8")
    metrics = compute_metrics(state)
    if json_path:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics

