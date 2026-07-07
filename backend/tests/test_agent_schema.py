from __future__ import annotations

from app.belief.graph import SocialBeliefGraph
from app.game.actions import ActionType, AgentAction
from app.game.engine import WerewolfEngine
from app.game.phases import Phase
from app.harness.agent_runner import AgentRunner
from app.harness.schema_validator import SchemaValidator


def test_agent_schema_validates_json() -> None:
    raw = AgentAction(action_type=ActionType.SKIP).model_dump_json()
    action, error = SchemaValidator().parse(raw)
    assert error == ""
    assert action is not None
    assert action.action_type == ActionType.SKIP


def test_repair_loop_falls_back_on_illegal_target() -> None:
    engine = WerewolfEngine()
    state = engine.setup_game()
    wolf = state.alive_wolves()[0]
    teammate = next(player for player in state.alive_wolves() if player.id != wolf.id)
    state.phase = Phase.WEREWOLF_KILL
    invalid = AgentAction(action_type=ActionType.WEREWOLF_KILL, target_player_id=teammate.id)
    obs = AgentRunner().projector.project(state, wolf.id)
    repaired, repairs, fallback, legality, rule_failed = AgentRunner().repair_loop.repair(
        state, obs, wolf.id, invalid, ActionType.WEREWOLF_KILL, SocialBeliefGraph()
    )
    assert fallback
    assert repairs >= 1
    assert legality["ok"]
    assert repaired.target_player_id != teammate.id
    assert rule_failed  # 规则验证失败标志

