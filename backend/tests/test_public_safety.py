from __future__ import annotations

from app.game.actions import ActionType
from app.game.context_projector import serialize_for_frontend
from app.game.engine import WerewolfEngine
from app.game.public_safety import PublicSafetyGuard, compress_public_speech
from app.game.roles import Role
from app.game.state import GameConfig


def test_public_guard_sanitizes_wolf_team_vote_leak() -> None:
    leak = (
        "投4号 — 狼队白天协调票型，目标是把好人注意力集中到P4身上。"
        "P1已经投了P4，且P4在发言中行为矛盾。作为P2，跟票P4既能巩固狼队票型，又能保持好人伪装。"
    )
    safe, changed, matches = PublicSafetyGuard().sanitize_public_text(
        leak,
        actor_role=Role.WEREWOLF,
        action_type=ActionType.VOTE,
        target_id=4,
        field="public_reason",
    )

    assert changed
    assert matches
    assert safe == "基于公开发言和票型，投给 P4。"
    assert "狼队" not in safe
    assert "好人伪装" not in safe


def test_frontend_player_mode_strips_private_events_profiles_and_traces() -> None:
    engine = WerewolfEngine(GameConfig(seed=20260522))
    state = engine.setup_game()
    engine.run_night(state)
    payload = serialize_for_frontend(state, reveal_hidden=False)
    dumped = str(payload)

    assert "private_payload" not in dumped
    assert "wolf_target" not in dumped
    assert "teammate_ids" not in dumped
    assert payload["agent_traces"] == []
    assert all("role" not in player for player in payload["players"])
    assert all("private_mind" not in profile for profile in payload["agent_profiles"].values())


def test_public_timeline_hides_private_night_actor_and_target() -> None:
    engine = WerewolfEngine(GameConfig(seed=20260522))
    state = engine.setup_game()
    engine.run_night(state)
    villager = next(player for player in state.players if player.role == Role.VILLAGER)

    obs = engine.agent_runner.projector.project(state, villager.id)
    hidden_night_events = [
        event
        for event in obs.public.public_timeline
        if event["public_payload"].get("night_action")
    ]

    assert hidden_night_events
    assert all(event["actor_id"] is None for event in hidden_night_events)
    assert all(event["target_id"] is None for event in hidden_night_events)


def test_reveal_hidden_preserves_night_action_private_reasons() -> None:
    engine = WerewolfEngine(GameConfig(seed=20260522))
    state = engine.setup_game()
    engine.run_night(state)
    payload = serialize_for_frontend(state, reveal_hidden=True)
    hidden_payload = serialize_for_frontend(state, reveal_hidden=False)

    hidden_text = str(hidden_payload)
    revealed_events = [
        event
        for event in payload["events"]
        if event["event_type"] in {"seer_checked", "witch_used_medicine"}
    ]

    assert revealed_events
    assert any(event["public_payload"].get("private_reason") for event in revealed_events)
    assert "private_reason" not in hidden_text


def test_speech_compression_keeps_complete_logic() -> None:
    speech = (
        "我先把账摊开，P3前置发言说只看票型，但后面又把P4的情绪反应当成主要依据。"
        "这两个标准不一致，所以我会优先审P3。"
        "如果后置位要保他，需要解释为什么这个标准变化是好人视角。"
    )
    compressed = compress_public_speech(speech, 78)

    assert len(compressed) <= 78
    assert compressed.endswith(("。", "！", "？"))
    assert "..." not in compressed
    assert "P3" in compressed
