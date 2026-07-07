from __future__ import annotations

from app.game.state import GameState


def export_replay(state: GameState) -> dict:
    return {
        "game_id": state.game_id,
        "status": state.status,
        "winner": state.winner.value if state.winner else None,
        "players": [player.model_dump(mode="json") for player in state.players],
        "events": [event.model_dump(mode="json") for event in state.events],
        "agent_traces": [trace.model_dump(mode="json") for trace in state.traces],
        "belief": state.belief,
        "agent_profiles": state.agent_profiles,
    }


def summarize_replay(replay: dict) -> dict:
    return {
        "game_id": replay.get("game_id"),
        "event_count": len(replay.get("events", [])),
        "trace_count": len(replay.get("agent_traces", [])),
        "winner": replay.get("winner"),
    }
