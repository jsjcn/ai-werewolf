from __future__ import annotations

import json

from app.belief.graph import SocialBeliefGraph
from app.core.llm_client import DeepSeekClient, LLMResponse
from app.game.actions import ActionType, AgentAction
from app.game.engine import WerewolfEngine
from app.game.phases import Phase
from app.game.roles import Faction
from app.game.state import GameConfig
from app.harness.agent_runner import AgentRunner
from app.harness.contracts import AgentDecisionEnvelope, AgentInputEnvelope


class CapturingVoteLLM(DeepSeekClient):
    def __init__(self) -> None:
        self.messages: list[dict] = []

    def complete_json(
        self,
        messages: list[dict],
        schema_hint: dict | None = None,
        *,
        timeout: int | None = None,
        retries: int = 1,
    ) -> LLMResponse:
        del schema_hint, timeout, retries
        self.messages = messages
        action = AgentAction(
            action_type=ActionType.VOTE,
            confidence=0.68,
            public_reason="根据公开发言和票型，我选择跟进当前最可疑的位置。",
            private_decision_summary="",
        )
        return LLMResponse(text=action.model_dump_json(), model="fake")


def test_agent_runner_records_input_and_decision_contracts() -> None:
    engine = WerewolfEngine(GameConfig(seed=20260522))
    state = engine.setup_game()
    state.day = 1
    state.phase = Phase.SPEECH
    player = state.alive_players()[0]

    trace, fallback_used = AgentRunner().decide(state, player.id, ActionType.SPEECH, SocialBeliefGraph())

    assert not fallback_used
    input_contract = AgentInputEnvelope.model_validate(trace.input_contract)
    decision_contract = AgentDecisionEnvelope.model_validate(trace.decision_contract)
    assert input_contract.contract_version == "agent-io/v1"
    assert input_contract.action_request.requested_action == ActionType.SPEECH
    assert input_contract.public_observation["phase"] == Phase.SPEECH.value
    assert decision_contract.input_envelope_id == input_contract.envelope_id
    assert decision_contract.executable_command.action_type == trace.parsed_action.action_type
    assert decision_contract.final_action == trace.parsed_action.model_dump(mode="json")
    assert any(check.policy_name == "rule_executor.legality" for check in decision_contract.policy_checks)


def test_public_expression_contract_excludes_private_wolf_context() -> None:
    state = WerewolfEngine(GameConfig(seed=20260522, use_llm=True)).setup_game()
    state.day = 1
    state.phase = Phase.VOTE
    wolf = state.alive_wolves()[0]
    enemy = next(player for player in state.alive_players() if player.faction == Faction.GOOD)
    state.wolf_team_memory = {
        "teammate_ids": [player.id for player in state.alive_wolves()],
        "last_vote_plan": {
            "primary_target": enemy.id,
            "coordination_note": "狼队白天协调票型",
        },
    }

    llm = CapturingVoteLLM()
    trace, fallback_used = AgentRunner(llm_client=llm).decide(state, wolf.id, ActionType.VOTE, SocialBeliefGraph())
    payload = json.loads(llm.messages[1]["content"])
    public_contract = AgentInputEnvelope.model_validate(payload["agent_input_contract"])

    assert not fallback_used
    assert public_contract.visibility == "public_expression"
    assert public_contract.private_observation == {}
    assert public_contract.role_extras == {}
    assert "wolf_team_memory" not in str(public_contract.model_dump(mode="json"))
    assert "狼队白天协调票型" not in str(payload)
    decision_contract = AgentDecisionEnvelope.model_validate(trace.decision_contract)
    assert decision_contract.executable_command.action_type == ActionType.VOTE
    assert decision_contract.executable_command.vote_target == trace.parsed_action.vote_target


def test_action_history_contains_decision_contract() -> None:
    engine = WerewolfEngine(GameConfig(seed=20260522))
    state = engine.setup_game()
    state.day = 1
    state.phase = Phase.VOTE
    player = state.alive_players()[0]

    AgentRunner().decide(state, player.id, ActionType.VOTE, SocialBeliefGraph())
    history = state.get_player(player.id).action_history[-1]

    decision_contract = AgentDecisionEnvelope.model_validate(history["decision_contract"])
    assert decision_contract.executable_command.action_type == ActionType.VOTE
    assert decision_contract.final_action["action_type"] == ActionType.VOTE.value
