from __future__ import annotations

import json
import random

from app.belief.graph import SocialBeliefGraph
from app.core.llm_client import DeepSeekClient
from app.game.actions import ActionType
from app.game.context_projector import ContextProjector
from app.game.rules import RuleExecutor
from app.game.state import AgentTrace, GameState

from .contracts import (
    AgentDecisionEnvelope,
    AgentInputEnvelope,
    PolicyCheckResult,
    legality_policy_check,
    public_isolation_policy_check,
    teammate_vote_policy_check,
)
from .discussion_formatter import DiscussionFormatter
from .fallback_stats import get_stats
from .isolation_policy import PublicActionIsolationPolicy
from .permission_hooks import PermissionHooks
from .player_agent import PlayerAgentRegistry, deep_merge_strategy
from .prompt_builder import PromptBuilder
from .repair_loop import RepairLoop
from .role_agents import HeuristicRoleAgent
from .schema_validator import SchemaValidator
from .wolf_memory import WolfCoordinator


class AgentRunner:
    def __init__(
        self,
        rules: RuleExecutor | None = None,
        rng: random.Random | None = None,
        llm_client: DeepSeekClient | None = None,
    ) -> None:
        self.rules = rules or RuleExecutor()
        self.projector = ContextProjector(self.rules)
        self.builder = PromptBuilder()
        self.validator = SchemaValidator()
        self.hooks = PermissionHooks()
        self.discussion_formatter = DiscussionFormatter()
        self.player_agents = PlayerAgentRegistry()
        self.heuristic = HeuristicRoleAgent(rng)
        self.repair_loop = RepairLoop(self.rules, self.heuristic)
        self.wolf_coordinator = WolfCoordinator()
        self.isolation_policy = PublicActionIsolationPolicy()
        self.llm = llm_client or DeepSeekClient()

    def decide(
        self,
        state: GameState,
        player_id: int,
        preferred_action: ActionType,
        belief: SocialBeliefGraph,
        strategy: dict | None = None,
    ) -> tuple[AgentTrace, bool]:
        player = state.get_player(player_id)
        existing_profile = state.agent_profiles.get(player.id) or state.agent_profiles.get(str(player.id))
        player_agent = self.player_agents.ensure(player, existing_profile)
        team_context = {}
        if player.role.value == "werewolf":
            team_context = self.wolf_coordinator.prepare_for_wolf(state, belief, player.id, preferred_action)
        observation = self.projector.project(state, player_id)
        interaction_type = self._interaction_type(preferred_action)
        formatted_input = self.discussion_formatter.format_for_agent(state, player_id, interaction_type)
        player_agent.observe_input(formatted_input)
        effective_strategy = deep_merge_strategy(strategy or {}, player_agent.strategy_overlay())
        if team_context:
            effective_strategy = deep_merge_strategy(effective_strategy, team_context)
        effective_strategy["formatted_discussion_input"] = formatted_input
        input_envelope = AgentInputEnvelope.from_runtime(
            observation=observation,
            preferred_action=preferred_action,
            formatted_input=formatted_input,
            strategy=effective_strategy,
        )
        prompt_summary = self.builder.summarize(observation, preferred_action.value)
        action = self.heuristic.decide(observation, preferred_action, belief, effective_strategy)
        raw = action.model_dump_json()
        team_policy_fallback = False
        llm_policy_fallback = False
        policy_checks: list[PolicyCheckResult] = []
        interception_layer = None  # 记录在哪一层被拦截

        if state.config.use_llm:
            if self.isolation_policy.is_public_action(preferred_action):
                public_strategy = self.isolation_policy.public_strategy(effective_strategy, observation)
                public_input_envelope = input_envelope.public_expression_view(
                    public_strategy=public_strategy,
                    approved_action=action,
                    declassified_facts=self.isolation_policy.declassified_facts(observation),
                )
                messages = self.builder.build_public_messages(
                    observation,
                    preferred_action.value,
                    public_strategy,
                    action,
                    public_input_envelope,
                )
                policy_checks.append(public_isolation_policy_check(True))
            else:
                messages = self.builder.build_messages(
                    observation,
                    preferred_action.value,
                    effective_strategy,
                    input_envelope,
                )

            # 记录狼人的输入（用于调试）
            if player.role.value == "werewolf" and preferred_action == ActionType.SPEECH:
                from pathlib import Path
                print(f"\n[DEBUG] Detected werewolf P{player_id} speech, logging input...\n")
                log_dir = Path("llm_input_logs")
                log_dir.mkdir(exist_ok=True)
                log_file = log_dir / f"werewolf_P{player_id}_day{state.day}_speech.json"
                try:
                    with open(log_file, "w", encoding="utf-8") as f:
                        json.dump({
                            "player_id": player_id,
                            "player_name": player.name,
                            "day": state.day,
                            "phase": state.phase.value,
                            "action_type": preferred_action.value,
                            "messages": messages,
                            "observation": observation.model_dump(mode="json"),
                            "strategy": effective_strategy,
                        }, f, indent=2, ensure_ascii=False)
                    print(f"[DEBUG] Werewolf P{player_id} input logged to: {log_file}\n")
                except Exception as e:
                    print(f"[DEBUG] Failed to log: {e}\n")

            response = self.llm.complete_json(
                messages,
                schema_hint={"type": "AgentAction"},
                timeout=state.config.discussion_timeout_seconds,
                retries=state.config.discussion_retry_count,
            )
            raw = response.text
            parsed, error = self.validator.parse(raw)

            # 记录JSON解析失败
            if parsed is None:
                if "json_decode_error" in error:
                    interception_layer = "json_parse"
                elif "schema_validation_error" in error:
                    interception_layer = "schema_validation"

            if parsed is not None and self.isolation_policy.is_public_action(preferred_action):
                accepted, reason = self.isolation_policy.validate_public_response(action, parsed)
                if accepted and not self.hooks.action_mentions_forbidden_identity(parsed, observation):
                    action = self.isolation_policy.merge_public_response(action, parsed)
                else:
                    action.private_decision_summary = f"Public LLM output rejected: {reason or 'permission hook'}"
                    llm_policy_fallback = True
                    # 记录拦截层
                    if not interception_layer:
                        if reason:
                            interception_layer = "public_isolation"
                        else:
                            interception_layer = "permission_hook"
                    policy_checks.append(public_isolation_policy_check(False, reason or "permission hook"))
            elif parsed is not None and not self.hooks.action_mentions_forbidden_identity(parsed, observation):
                action = parsed
            else:
                action.private_decision_summary = f"LLM output rejected: {error or 'permission hook'}"
                llm_policy_fallback = True
                # 记录拦截层（如果之前没记录）
                if not interception_layer:
                    if error:
                        # error已经在上面的parse结果中记录了
                        pass
                    else:
                        interception_layer = "permission_hook"

        team_policy_reason = self.wolf_coordinator.teammate_vote_policy_reason(observation, action, effective_strategy)
        if team_policy_reason:
            action = self.heuristic.fallback(observation, preferred_action, belief, team_policy_reason, effective_strategy)
            team_policy_fallback = True
            if not interception_layer:
                interception_layer = "wolf_coordination"
            policy_checks.append(teammate_vote_policy_check(False, team_policy_reason))
        elif player.role.value == "werewolf" and preferred_action == ActionType.VOTE:
            policy_checks.append(teammate_vote_policy_check(True))

        action, repairs, fallback_used, legality, rule_failed = self.repair_loop.repair(
            state, observation, player_id, action, preferred_action, belief, effective_strategy
        )
        fallback_used = fallback_used or team_policy_fallback or llm_policy_fallback

        # 如果规则验证失败且之前没有记录拦截层，记录为规则验证层
        if rule_failed and not interception_layer:
            interception_layer = "rule_validation"

        policy_checks.append(legality_policy_check(legality, repairs))

        # 记录统计数据（仅在使用LLM时）
        if state.config.use_llm:
            stats = get_stats()
            stats.record_llm_call(fallback_used, interception_layer)

            # 每10次调用打印一次报告
            if stats.total_llm_calls % 10 == 0:
                print("\n" + "="*60)
                print(f"[FALLBACK STATS] Total calls: {stats.total_llm_calls}, "
                      f"Fallback: {stats.total_fallback_used}, "
                      f"Rate: {stats.total_fallback_used/stats.total_llm_calls*100:.2f}%")
                print("="*60 + "\n")
        decision_envelope = AgentDecisionEnvelope.from_action(
            input_envelope=input_envelope,
            action=action,
            policy_checks=policy_checks,
            repair_count=repairs,
            fallback_used=fallback_used,
        )
        trace = AgentTrace(
            game_id=state.game_id,
            player_id=player_id,
            day=state.day,
            phase=state.phase,
            observation_json={
                **observation.model_dump(mode="json"),
                "formatted_discussion_input": formatted_input,
                "player_agent_profile_before": player_agent.model_dump(mode="json"),
            },
            prompt_summary=prompt_summary,
            raw_model_output=raw,
            parsed_action=action,
            repair_count=repairs,
            legality_result=legality,
            fallback_used=fallback_used,
            input_contract=input_envelope.model_dump(mode="json"),
            decision_contract=decision_envelope.model_dump(mode="json"),
        )
        player_agent.learn_from_trace(trace)
        state.agent_profiles = {**state.agent_profiles, **self.player_agents.export()}
        state.get_player(player_id).action_history.append(
            {
                "day": state.day,
                "phase": state.phase.value,
                "action": json.loads(action.model_dump_json()),
                "decision_contract": decision_envelope.model_dump(mode="json"),
                "fallback_used": fallback_used,
                "repair_count": repairs,
            }
        )
        state.traces.append(trace)
        return trace, fallback_used

    def _interaction_type(self, preferred_action: ActionType) -> str:
        if preferred_action == ActionType.SPEECH:
            return "speech"
        if preferred_action == ActionType.VOTE:
            return "vote"
        if preferred_action == ActionType.LAST_WORDS:
            return "last_words"
        if preferred_action in {
            ActionType.WEREWOLF_KILL,
            ActionType.SEER_CHECK,
            ActionType.WITCH_SAVE,
            ActionType.WITCH_POISON,
            ActionType.HUNTER_SHOOT,
        }:
            return "skill"
        return "status"
