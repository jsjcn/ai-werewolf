from __future__ import annotations

from app.belief.graph import SocialBeliefGraph
from app.game.actions import ActionType, AgentAction
from app.game.context_projector import Observation
from app.game.rules import RuleExecutor
from app.game.state import GameState

from .role_agents import HeuristicRoleAgent


class RepairLoop:
    def __init__(self, rules: RuleExecutor, heuristic: HeuristicRoleAgent, max_repairs: int = 2) -> None:
        self.rules = rules
        self.heuristic = heuristic
        self.max_repairs = max_repairs

    def repair(
        self,
        state: GameState,
        observation: Observation,
        player_id: int,
        action: AgentAction,
        preferred_action: ActionType,
        belief: SocialBeliefGraph,
        strategy: dict | None = None,
    ) -> tuple[AgentAction, int, bool, dict, bool]:
        """
        Returns:
            (action, repair_count, fallback_used, validation_dict, rule_validation_failed)
        """
        validation = self.rules.validate_action(state, player_id, action)
        if validation.ok:
            return action, 0, False, validation.model_dump(), False

        # 规则验证失败
        current = action
        last_validation = validation
        for count in range(1, self.max_repairs + 1):
            current = self.heuristic.fallback(observation, preferred_action, belief, last_validation.reason, strategy)
            last_validation = self.rules.validate_action(state, player_id, current)
            if last_validation.ok:
                return current, count, True, last_validation.model_dump(), True

        skip = AgentAction(
            action_type=ActionType.SKIP,
            confidence=0.0,
            public_reason="fallback skip",
            private_decision_summary=f"Fallback skip after repair failed: {last_validation.reason}",
        )
        return skip, self.max_repairs, True, last_validation.model_dump(), True
