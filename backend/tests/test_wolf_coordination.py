from __future__ import annotations

from app.belief.graph import SocialBeliefGraph
from app.core.llm_client import DeepSeekClient, LLMResponse
from app.game.actions import ActionType, AgentAction
from app.game.engine import WerewolfEngine
from app.game.phases import Phase
from app.game.roles import Faction
from app.game.state import AgentTrace, GameConfig
from app.harness.agent_runner import AgentRunner


class TeammateVoteLLM(DeepSeekClient):
    def __init__(self, teammate_id: int) -> None:
        self.teammate_id = teammate_id

    def complete_json(
        self,
        messages: list[dict],
        schema_hint: dict | None = None,
        *,
        timeout: int | None = None,
        retries: int = 1,
    ) -> LLMResponse:
        del messages, schema_hint, timeout, retries
        action = AgentAction(
            action_type=ActionType.VOTE,
            target_player_id=self.teammate_id,
            vote_target=self.teammate_id,
            confidence=0.8,
            public_reason=f"跟票 P{self.teammate_id}",
            private_decision_summary="bad teammate vote",
        )
        return LLMResponse(text=action.model_dump_json(), model="fake")


class CapturingPublicLLM(DeepSeekClient):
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
            confidence=0.72,
            public_reason="根据公开发言和票型，这一票应该压到当前最可疑的位置。",
            private_decision_summary="",
        )
        return LLMResponse(text=action.model_dump_json(), model="fake")


class ScriptedWolfDiscussionRunner:
    def __init__(self, first_target: int, second_target: int) -> None:
        self.first_target = first_target
        self.second_target = second_target
        self.calls = 0

    def decide(self, state, player_id, preferred_action, belief, strategy=None):  # noqa: ANN001, ANN201
        del belief, strategy
        self.calls += 1
        target = self.first_target
        if self.calls == 2:
            target = self.second_target
        if self.calls >= 3:
            target = self.first_target
        action = AgentAction(
            action_type=preferred_action,
            target_player_id=target,
            speech=f"P{player_id}: 我建议刀 P{target}。",
            private_decision_summary=f"scripted target P{target}",
        )
        trace = AgentTrace(
            game_id=state.game_id,
            player_id=player_id,
            day=state.day,
            phase=state.phase,
            observation_json={},
            prompt_summary="scripted wolf discussion",
            raw_model_output=action.model_dump_json(),
            parsed_action=action,
        )
        return trace, False


def test_wolf_night_discussion_repeats_until_consensus() -> None:
    base_engine = WerewolfEngine(GameConfig(seed=20260522))
    state = base_engine.setup_game()
    state.day = 1
    state.phase = Phase.WEREWOLF_KILL
    wolves = state.alive_wolves()
    enemies = [player for player in state.alive_players() if player.faction == Faction.GOOD]

    runner = ScriptedWolfDiscussionRunner(enemies[0].id, enemies[1].id)
    engine = WerewolfEngine(state.config, agent_runner=runner)
    target = engine._wolf_night_discussion_until_consensus(state)

    assert len(wolves) == 2
    assert target == enemies[0].id
    assert runner.calls == 4
    assert any(chat["speaker_role"] == "system" for chat in state.wolf_team_private_chat)
    assert any(chat["speaker_role"] == "consensus" for chat in state.wolf_team_private_chat)


def test_wolf_night_discussion_preferred_target_is_used_next_round() -> None:
    state = WerewolfEngine(GameConfig(seed=20260522)).setup_game()
    state.day = 1
    state.phase = Phase.WEREWOLF_KILL
    wolf = state.alive_wolves()[0]
    enemy = next(player for player in state.alive_players() if player.faction == Faction.GOOD)
    state.wolf_team_memory = {
        "teammate_ids": [player.id for player in state.alive_wolves()],
        "night_discussion": {
            "preferred_target": enemy.id,
            "instruction": f"上一轮未达成一致；下一轮优先收敛到 P{enemy.id}。",
        },
    }

    trace, fallback_used = AgentRunner().decide(state, wolf.id, ActionType.WEREWOLF_KILL, SocialBeliefGraph())

    assert not fallback_used
    assert trace.parsed_action.target_player_id == enemy.id


def test_wolf_chat_speech_target_normalizes_json_target() -> None:
    engine = WerewolfEngine(GameConfig(seed=20260522))
    state = engine.setup_game()
    enemy_ids = [player.id for player in state.alive_players() if player.faction == Faction.GOOD]
    action = AgentAction(
        action_type=ActionType.WEREWOLF_KILL,
        target_player_id=enemy_ids[1],
        speech=f"我建议今晚统一刀口为P{enemy_ids[0]}，先处理这个位置。",
    )

    normalized = engine._normalize_wolf_kill_action(state, action)

    assert normalized.target_player_id == enemy_ids[0]
    assert "Normalized night target" in normalized.private_decision_summary


def test_wolf_vote_plan_prefers_enemy_over_saveable_teammate() -> None:
    state = WerewolfEngine(GameConfig(seed=20260522)).setup_game()
    state.day = 1
    state.phase = Phase.VOTE
    wolf, teammate = state.alive_wolves()
    enemy = next(player for player in state.alive_players() if player.faction == Faction.GOOD)
    belief = SocialBeliefGraph()
    belief.ensure_player(teammate.id).suspicion_score = 0.99
    belief.ensure_player(enemy.id).suspicion_score = 0.6

    trace, fallback_used = AgentRunner().decide(state, wolf.id, ActionType.VOTE, belief)

    assert not fallback_used
    assert trace.parsed_action.chosen_target() != teammate.id
    plan = state.wolf_team_memory["last_vote_plan"]
    assert teammate.id in plan["avoid_targets"]
    assert not plan["bus_allowed"]


def test_wolf_policy_rejects_llm_teammate_vote_without_bus_plan() -> None:
    state = WerewolfEngine(GameConfig(seed=20260522, use_llm=True)).setup_game()
    state.day = 1
    state.phase = Phase.VOTE
    wolf, teammate = state.alive_wolves()
    enemy = next(player for player in state.alive_players() if player.faction == Faction.GOOD)
    belief = SocialBeliefGraph()
    belief.ensure_player(enemy.id).suspicion_score = 0.7

    runner = AgentRunner(llm_client=TeammateVoteLLM(teammate.id))
    trace, fallback_used = runner.decide(state, wolf.id, ActionType.VOTE, belief)

    assert fallback_used
    assert trace.parsed_action.chosen_target() != teammate.id
    assert "Public LLM output rejected" in trace.parsed_action.private_decision_summary


def test_wolf_public_vote_prompt_excludes_private_team_context() -> None:
    state = WerewolfEngine(GameConfig(seed=20260522, use_llm=True)).setup_game()
    state.day = 1
    state.phase = Phase.VOTE
    wolf = state.alive_wolves()[0]
    belief = SocialBeliefGraph()
    state.wolf_team_memory = {
        "teammate_ids": [player.id for player in state.alive_wolves()],
        "last_vote_plan": {
            "primary_target": 4,
            "coordination_note": "狼队白天协调票型，目标是把好人注意力集中到P4身上。",
        },
    }

    llm = CapturingPublicLLM()
    trace, fallback_used = AgentRunner(llm_client=llm).decide(state, wolf.id, ActionType.VOTE, belief)
    prompt_text = str(llm.messages)

    assert not fallback_used
    assert trace.parsed_action.action_type == ActionType.VOTE
    assert "wolf_team_memory" not in prompt_text
    assert "wolf_vote_plan" not in prompt_text
    assert "teammate_ids" not in prompt_text
    assert "狼队白天协调票型" not in prompt_text
    assert "assigned_game_role" not in prompt_text
    assert "private_mind" not in prompt_text


def test_wolf_vote_plan_allows_bus_when_teammate_is_unsavable() -> None:
    state = WerewolfEngine(GameConfig(seed=20260522)).setup_game()
    state.day = 1
    state.phase = Phase.VOTE
    wolf, teammate = state.alive_wolves()
    enemies = [player for player in state.alive_players() if player.faction == Faction.GOOD]
    primary_enemy = enemies[0]
    belief = SocialBeliefGraph()
    belief.ensure_player(teammate.id).suspicion_score = 0.95
    belief.ensure_player(primary_enemy.id).suspicion_score = 0.7
    state.public_votes = [
        {"day": 1, "voter_id": enemies[1].id, "target_id": teammate.id},
        {"day": 1, "voter_id": enemies[2].id, "target_id": teammate.id},
        {"day": 1, "voter_id": enemies[3].id, "target_id": teammate.id},
        {"day": 1, "voter_id": teammate.id, "target_id": primary_enemy.id},
        {"day": 1, "voter_id": primary_enemy.id, "target_id": teammate.id},
    ]

    trace, fallback_used = AgentRunner().decide(state, wolf.id, ActionType.VOTE, belief)

    assert not fallback_used
    assert trace.parsed_action.chosen_target() == teammate.id
    plan = state.wolf_team_memory["last_vote_plan"]
    assert plan["bus_allowed"]
    assert plan["bus_target"] == teammate.id
