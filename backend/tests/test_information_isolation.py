from __future__ import annotations

from app.game.context_projector import ContextProjector, serialize_for_frontend
from app.game.engine import WerewolfEngine
from app.game.phases import Phase
from app.game.roles import Role
from app.game.state import GameConfig


def _setup_state(num_players: int = 6):
    engine = WerewolfEngine(GameConfig(num_players=num_players))
    state = engine.setup_game()
    return engine, state


def _player_with_role(state, role: Role):
    return next(player for player in state.players if player.role == role)


def test_villager_cannot_see_roles() -> None:
    _, state = _setup_state()
    villager = _player_with_role(state, Role.VILLAGER)
    obs = ContextProjector().project(state, villager.id)
    public_dump = obs.public.model_dump()
    assert "role" not in str(public_dump["alive_players"])
    assert obs.private.self_role == "villager"


def test_villager_cannot_see_night_actions() -> None:
    engine, state = _setup_state()
    engine.run_night(state)
    villager = next(player for player in state.players if player.role == Role.VILLAGER and player.alive)
    obs = ContextProjector().project(state, villager.id)
    public_text = str(obs.public.model_dump())
    assert "wolf_target" not in public_text
    assert "private_payload" not in public_text


def test_werewolf_cannot_see_seer_results() -> None:
    engine, state = _setup_state()
    engine.run_night(state)
    wolf = next(player for player in state.players if player.role == Role.WEREWOLF)
    obs = ContextProjector().project(state, wolf.id)
    assert obs.role_extras.latest_check_result is None
    assert obs.role_extras.own_check_history == []


def test_seer_can_only_see_own_results() -> None:
    engine, state = _setup_state()
    engine.run_night(state)
    seer = _player_with_role(state, Role.SEER)
    obs = ContextProjector().project(state, seer.id)
    assert all(item["seer_id"] == seer.id for item in obs.role_extras.own_check_history)


def test_witch_can_see_night_victim_but_not_wolves() -> None:
    _, state = _setup_state()
    witch = _player_with_role(state, Role.WITCH)
    target = next(player for player in state.players if player.id != witch.id)
    state.phase = Phase.WITCH_ACTION
    state.night_target = target.id
    obs = ContextProjector().project(state, witch.id)
    assert obs.role_extras.current_night_victim == target.id
    assert obs.role_extras.wolf_teammates == []


def test_hunter_cannot_see_wolves() -> None:
    _, state = _setup_state(num_players=9)
    hunter = _player_with_role(state, Role.HUNTER)
    obs = ContextProjector().project(state, hunter.id)
    assert obs.role_extras.wolf_teammates == []
    assert "werewolf" not in str(obs.public.model_dump())


def test_public_observation_has_no_private_fields() -> None:
    _, state = _setup_state()
    villager = _player_with_role(state, Role.VILLAGER)
    public = ContextProjector().project(state, villager.id).public.model_dump()
    assert "private_results" not in str(public)
    assert "self_role" not in str(public)


def test_frontend_player_mode_has_no_hidden_identity() -> None:
    _, state = _setup_state()
    payload = serialize_for_frontend(state, reveal_hidden=False)
    assert all("role" not in player for player in payload["players"])
    assert all("faction" not in player for player in payload["players"])
