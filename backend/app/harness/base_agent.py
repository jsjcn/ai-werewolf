from __future__ import annotations

from app.belief.graph import SocialBeliefGraph
from app.game.actions import ActionType, AgentAction
from app.game.context_projector import Observation


class BaseAgent:
    def decide(
        self,
        observation: Observation,
        preferred_action: ActionType,
        belief: SocialBeliefGraph,
    ) -> AgentAction:
        raise NotImplementedError

