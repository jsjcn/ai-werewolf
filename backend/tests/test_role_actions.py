from __future__ import annotations

from app.game.actions import ActionType, AgentAction
from app.game.engine import WerewolfEngine
from app.game.phases import Phase
from app.game.roles import Role
from app.game.rules import RuleExecutor
from app.game.state import GameConfig


def test_witch_medicine_single_use() -> None:
    engine = WerewolfEngine()
    state = engine.setup_game()
    witch = next(player for player in state.players if player.role == Role.WITCH)
    victim = next(player for player in state.players if player.id != witch.id)
    state.phase = Phase.WITCH_ACTION
    state.night_target = victim.id
    rules = RuleExecutor()
    action = AgentAction(action_type=ActionType.WITCH_SAVE, target_player_id=victim.id)
    assert rules.validate_action(state, witch.id, action).ok
    witch.skill_state["antidote"] = False
    assert not rules.validate_action(state, witch.id, action).ok


def test_hunter_shot_legality() -> None:
    engine = WerewolfEngine(GameConfig(num_players=9))
    state = engine.setup_game()
    hunter = next(player for player in state.players if player.role == Role.HUNTER)
    target = next(player for player in state.players if player.id != hunter.id and player.alive)
    state.phase = Phase.HUNTER_SHOT
    hunter.alive = False
    hunter.skill_state["can_shoot"] = True
    action = AgentAction(action_type=ActionType.HUNTER_SHOOT, target_player_id=target.id)
    assert RuleExecutor().validate_action(state, hunter.id, action).ok


def test_dead_player_cannot_vote() -> None:
    engine = WerewolfEngine()
    state = engine.setup_game()
    voter = state.players[0]
    target = state.players[1]
    voter.alive = False
    state.phase = Phase.VOTE
    action = AgentAction(action_type=ActionType.VOTE, target_player_id=target.id, vote_target=target.id)
    assert not RuleExecutor().validate_action(state, voter.id, action).ok
