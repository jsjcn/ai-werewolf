from __future__ import annotations

import json

from app.belief.graph import SocialBeliefGraph
from app.game.actions import ActionType
from app.game.engine import WerewolfEngine
from app.game.phases import Phase
from app.harness.agent_runner import AgentRunner
from app.harness.player_agent import PlayerAgentRegistry


def test_player_profile_has_vivid_virtual_persona() -> None:
    state = WerewolfEngine().setup_game()
    player = state.players[0]

    profile = PlayerAgentRegistry().ensure(player)
    assert profile.persona is not None
    assert profile.private_mind is not None
    assert profile.persona.name
    assert profile.persona.occupation
    assert len(profile.persona.public_image) >= 12
    assert len(profile.persona.signature_phrases) >= 2
    assert len(profile.private_mind.attention_bias) >= 2

    overlay = profile.strategy_overlay()
    roleplay = overlay["roleplay"]
    assert roleplay["virtual_player"]["name"] == profile.persona.name
    assert roleplay["assigned_game_role"]["role"] == player.role.value
    assert "双层角色扮演契约" in roleplay["system_prompt"]
    assert "先保持虚拟玩家的人格连续性" in roleplay["roleplay_directive"]


def test_prompt_builder_includes_two_layer_roleplay_contract() -> None:
    state = WerewolfEngine().setup_game()
    player = state.players[0]
    runner = AgentRunner()
    profile = runner.player_agents.ensure(player)
    observation = runner.projector.project(state, player.id)

    messages = runner.builder.build_messages(observation, ActionType.SPEECH.value, profile.strategy_overlay())
    assert profile.persona is not None
    assert profile.persona.name in messages[0]["content"]

    payload = json.loads(messages[1]["content"])
    contract = payload["roleplay_contract"]
    assert contract["mode"] == "two_layer_roleplay_agent"
    assert contract["layer_1_virtual_player"]["name"] == profile.persona.name
    assert contract["layer_2_assigned_game_role"]["role"] == player.role.value
    assert any("不得逐字公开 layer_1_private_mind" in item for item in payload["hard_requirements"])


def test_heuristic_speech_uses_persona_voice_without_leaking_hidden_role() -> None:
    state = WerewolfEngine().setup_game()
    state.phase = Phase.SPEECH
    player = state.players[0]
    runner = AgentRunner()

    trace, fallback_used = runner.decide(state, player.id, ActionType.SPEECH, SocialBeliefGraph())
    profile = state.agent_profiles.get(player.id) or state.agent_profiles[str(player.id)]
    speech = trace.parsed_action.speech or ""

    assert not fallback_used
    assert profile["persona"]["name"] in speech
    assert profile["persona"]["nickname"] in speech
    assert "我的狼队友" not in speech
    assert "完整隐藏身份表" not in speech
    assert len(speech) >= 30
