from __future__ import annotations

from app.game.engine import WerewolfEngine
from app.game.events import EventType
from app.game.roles import Role
from app.game.state import GameConfig


def test_engine_runs_complete_game() -> None:
    state = WerewolfEngine().run_full_game()
    assert state.status == "finished"
    assert state.winner is not None
    assert state.rounds >= 1
    assert state.events
    assert state.traces


def test_step_alternates_night_and_day_discussion() -> None:
    config = GameConfig(num_players=6, seed=20260522)
    state = WerewolfEngine(config).setup_game()

    WerewolfEngine(config).step(state)
    assert state.day == 1
    assert state.phase.value == "night_start"
    assert not any(speech.get("day") == 1 for speech in state.public_speeches)

    # Step multiple times to advance through day phases (announcement, then individual speeches)
    for _ in range(15):
        if state.status == "finished":
            break
        if any(speech.get("day") == 1 for speech in state.public_speeches):
            break
        WerewolfEngine(config).step(state)

    assert state.status == "finished" or any(speech.get("day") == 1 for speech in state.public_speeches)
    for speech in state.public_speeches:
        profile = state.agent_profiles.get(speech["player_id"]) or state.agent_profiles.get(str(speech["player_id"]))
        assert profile
        assert profile["turns_observed"] >= 1


def test_night_death_last_words_wait_until_day_announcement() -> None:
    engine = WerewolfEngine(GameConfig(num_players=6, seed=20260522))
    state = engine.setup_game()
    witch = next(player for player in state.players if player.role == Role.WITCH)
    witch.skill_state["antidote"] = False

    engine.run_night(state)
    night_deaths = [player.id for player in state.players if player.death_reason == "night_kill"]

    assert night_deaths
    assert not any(event.event_type == EventType.DAY_ANNOUNCED for event in state.events)
    assert not any(
        event.event_type == EventType.LAST_WORDS_SPOKEN and event.actor_id in night_deaths
        for event in state.events
    )

    engine._start_day_announcement(state)
    event_keys = [(event.event_type, event.actor_id) for event in state.events]
    day_index = next(index for index, item in enumerate(event_keys) if item[0] == EventType.DAY_ANNOUNCED)
    last_words_index = next(
        index
        for index, item in enumerate(event_keys)
        if item[0] == EventType.LAST_WORDS_SPOKEN and item[1] in night_deaths
    )

    assert day_index < last_words_index
