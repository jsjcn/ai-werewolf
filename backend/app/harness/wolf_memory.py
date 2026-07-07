from __future__ import annotations

from collections import Counter

from pydantic import BaseModel, Field

from app.belief.graph import SocialBeliefGraph
from app.game.actions import ActionType, AgentAction
from app.game.context_projector import Observation
from app.game.roles import Role
from app.game.state import GameState


class WolfVotePlan(BaseModel):
    day: int
    primary_target: int | None = None
    backup_target: int | None = None
    avoid_targets: list[int] = Field(default_factory=list)
    bus_allowed: bool = False
    bus_target: int | None = None
    bus_reason: str = ""
    rationale: str = ""
    target_scores: dict[str, float] = Field(default_factory=dict)
    vote_wagons: dict[str, int] = Field(default_factory=dict)
    coordination_note: str = ""


class WolfTeamMemory(BaseModel):
    teammate_ids: list[int] = Field(default_factory=list)
    public_suspicion: dict[str, float] = Field(default_factory=dict)
    suspected_power_roles: dict[str, str] = Field(default_factory=dict)
    vote_wagons: dict[str, int] = Field(default_factory=dict)
    cover_stories: dict[str, str] = Field(default_factory=dict)
    team_plan: dict[str, dict] = Field(default_factory=dict)
    night_discussion: dict = Field(default_factory=dict)
    last_vote_plan: dict | None = None
    last_updated_day: int = 0


class WolfCoordinator:
    """Maintains shared wolf-side memory and creates team-friendly vote plans."""

    def prepare_for_wolf(
        self,
        state: GameState,
        belief: SocialBeliefGraph,
        actor_id: int,
        preferred_action: ActionType,
    ) -> dict:
        memory = self.update_memory(state, belief)
        context = {"wolf_team_memory": memory.model_dump(mode="json")}
        if preferred_action == ActionType.VOTE:
            plan = self.build_vote_plan(state, belief, actor_id)
            memory.last_vote_plan = plan.model_dump(mode="json")
            memory.team_plan["vote"] = plan.model_dump(mode="json")
            state.wolf_team_memory = memory.model_dump(mode="json")
            context["wolf_team_memory"] = state.wolf_team_memory
            context["wolf_vote_plan"] = memory.last_vote_plan
        if preferred_action == ActionType.WEREWOLF_KILL and memory.night_discussion:
            context["wolf_night_discussion"] = memory.night_discussion
        return context

    def update_memory(self, state: GameState, belief: SocialBeliefGraph) -> WolfTeamMemory:
        memory = self._load_memory(state)
        wolf_ids = self._wolf_ids(state)
        alive_ids = [player.id for player in state.alive_players()]
        memory.teammate_ids = wolf_ids
        memory.public_suspicion = {
            str(player_id): round(belief.ensure_player(player_id).suspicion_score, 4)
            for player_id in alive_ids
        }
        memory.vote_wagons = {str(target): count for target, count in self._vote_wagons(state).items()}
        memory.suspected_power_roles = self._suspected_power_roles(belief, alive_ids, set(wolf_ids))
        memory.cover_stories = {
            str(wolf_id): "follow the shared vote plan unless a teammate is already unsavable"
            for wolf_id in wolf_ids
        }
        memory.last_updated_day = state.day
        state.wolf_team_memory = memory.model_dump(mode="json")
        return memory

    def build_vote_plan(self, state: GameState, belief: SocialBeliefGraph, actor_id: int) -> WolfVotePlan:
        wolf_ids = set(self._wolf_ids(state))
        alive_ids = [player.id for player in state.alive_players()]
        enemy_ids = [player_id for player_id in alive_ids if player_id not in wolf_ids]
        vote_wagons = self._vote_wagons(state)
        target_scores = {
            enemy_id: self._enemy_vote_utility(belief, enemy_id, vote_wagons)
            for enemy_id in enemy_ids
            if enemy_id != actor_id
        }
        ranked_enemies = sorted(target_scores, key=lambda pid: (target_scores[pid], pid), reverse=True)
        primary = ranked_enemies[0] if ranked_enemies else None
        backup = ranked_enemies[1] if len(ranked_enemies) > 1 else None

        bus_target, bus_reason = self._bus_candidate(state, belief, actor_id, vote_wagons, primary)
        bus_allowed = bus_target is not None
        if bus_allowed:
            primary = bus_target

        avoid_targets = sorted(wolf_id for wolf_id in wolf_ids if wolf_id != actor_id)
        if bus_allowed and bus_target in avoid_targets:
            avoid_targets.remove(bus_target)

        rationale = "Coordinate wolves onto the highest-utility non-wolf target."
        if bus_allowed:
            rationale = "A teammate appears unsavable; voting there may preserve cover for surviving wolves."

        return WolfVotePlan(
            day=state.day,
            primary_target=primary,
            backup_target=backup,
            avoid_targets=avoid_targets,
            bus_allowed=bus_allowed,
            bus_target=bus_target,
            bus_reason=bus_reason,
            rationale=rationale,
            target_scores={str(pid): round(score, 4) for pid, score in target_scores.items()},
            vote_wagons={str(target): count for target, count in vote_wagons.items()},
            coordination_note="Prefer the shared primary target; vote a teammate only when bus_allowed is true.",
        )

    def teammate_vote_policy_reason(
        self,
        observation: Observation,
        action: AgentAction,
        strategy: dict,
    ) -> str | None:
        if observation.private.self_role != Role.WEREWOLF.value or action.action_type != ActionType.VOTE:
            return None
        target = action.chosen_target()
        if target is None or target not in set(observation.role_extras.wolf_teammates):
            return None

        plan = strategy.get("wolf_vote_plan") or {}
        bus_allowed = bool(plan.get("bus_allowed"))
        bus_target = self._as_int(plan.get("bus_target"))
        if bus_allowed and bus_target == target:
            return None
        primary = plan.get("primary_target")
        return (
            f"Rejected teammate vote on P{target}; shared wolf plan prefers P{primary} "
            "and has not authorized a bus vote."
        )

    def _load_memory(self, state: GameState) -> WolfTeamMemory:
        if state.wolf_team_memory:
            return WolfTeamMemory.model_validate(state.wolf_team_memory)
        return WolfTeamMemory(teammate_ids=self._wolf_ids(state), last_updated_day=state.day)

    def _wolf_ids(self, state: GameState) -> list[int]:
        return sorted(player.id for player in state.players if player.role == Role.WEREWOLF)

    def _vote_wagons(self, state: GameState) -> dict[int, int]:
        votes = [
            vote.get("target_id")
            for vote in state.public_votes
            if vote.get("day") == state.day and vote.get("target_id") is not None
        ]
        return dict(Counter(int(target) for target in votes))

    def _suspected_power_roles(
        self,
        belief: SocialBeliefGraph,
        alive_ids: list[int],
        wolf_ids: set[int],
    ) -> dict[str, str]:
        suspected: dict[str, str] = {}
        for player_id in alive_ids:
            if player_id in wolf_ids:
                continue
            node = belief.ensure_player(player_id)
            if node.claimed_role in {"seer", "witch", "hunter"}:
                suspected[str(player_id)] = node.claimed_role
            elif node.god_likelihood >= 0.35:
                suspected[str(player_id)] = "possible_power_role"
        return suspected

    def _enemy_vote_utility(
        self,
        belief: SocialBeliefGraph,
        target_id: int,
        vote_wagons: dict[int, int],
    ) -> float:
        node = belief.ensure_player(target_id)
        claim_bonus = 0.2 if node.claimed_role in {"seer", "witch", "hunter"} else 0.0
        return (
            0.45 * node.suspicion_score
            + 0.25 * node.god_likelihood
            + 0.15 * node.influence_score
            + 0.08 * vote_wagons.get(target_id, 0)
            + claim_bonus
        )

    def _bus_candidate(
        self,
        state: GameState,
        belief: SocialBeliefGraph,
        actor_id: int,
        vote_wagons: dict[int, int],
        primary_enemy: int | None,
    ) -> tuple[int | None, str]:
        teammate_ids = [
            player.id
            for player in state.alive_wolves()
            if player.id != actor_id
        ]
        if not teammate_ids:
            return None, ""

        best_teammate = max(
            teammate_ids,
            key=lambda pid: (
                self._teammate_pressure(belief, pid, vote_wagons),
                vote_wagons.get(pid, 0),
                pid,
            ),
        )
        pressure = self._teammate_pressure(belief, best_teammate, vote_wagons)
        if pressure < 0.85:
            return None, ""
        if self._teammate_saveable(state, vote_wagons, best_teammate, primary_enemy):
            return None, ""
        return (
            best_teammate,
            f"P{best_teammate} is under severe public pressure and cannot be saved by the remaining vote tempo.",
        )

    def _teammate_pressure(
        self,
        belief: SocialBeliefGraph,
        teammate_id: int,
        vote_wagons: dict[int, int],
    ) -> float:
        node = belief.ensure_player(teammate_id)
        top_votes = max(vote_wagons.values(), default=0)
        wagon_bonus = 0.18 * vote_wagons.get(teammate_id, 0)
        leader_bonus = 0.15 if vote_wagons.get(teammate_id, 0) and vote_wagons.get(teammate_id, 0) == top_votes else 0.0
        return node.suspicion_score + wagon_bonus + leader_bonus

    def _teammate_saveable(
        self,
        state: GameState,
        vote_wagons: dict[int, int],
        teammate_id: int,
        primary_enemy: int | None,
    ) -> bool:
        if primary_enemy is None:
            return False
        votes_cast = sum(vote_wagons.values())
        remaining_votes = max(0, len(state.alive_players()) - votes_cast)
        teammate_votes = vote_wagons.get(teammate_id, 0)
        enemy_votes = vote_wagons.get(primary_enemy, 0)
        return enemy_votes + remaining_votes >= teammate_votes

    def _as_int(self, value: object) -> int | None:
        if value is None:
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None
