from __future__ import annotations

from collections import Counter

from .actions import ActionType, ActionValidationResult, AgentAction
from .phases import Phase
from .roles import Role
from .state import GameState, PlayerState


class RuleExecutor:
    def allowed_actions_for_player(self, state: GameState, player_id: int) -> list[ActionType]:
        player = state.get_player(player_id)
        if state.status == "finished":
            return []
        if state.phase == Phase.LAST_WORDS and not player.alive:
            return [ActionType.LAST_WORDS, ActionType.SKIP]
        if state.phase == Phase.HUNTER_SHOT and player.role == Role.HUNTER:
            if player.skill_state.get("can_shoot") and not player.skill_state.get("shot_used"):
                return [ActionType.HUNTER_SHOOT, ActionType.SKIP]
        if not player.alive:
            return []
        if state.phase == Phase.WEREWOLF_KILL and player.role == Role.WEREWOLF:
            return [ActionType.WEREWOLF_KILL, ActionType.SKIP]
        if state.phase == Phase.SEER_CHECK and player.role == Role.SEER:
            return [ActionType.SEER_CHECK, ActionType.SKIP]
        if state.phase == Phase.WITCH_ACTION and player.role == Role.WITCH:
            actions = [ActionType.SKIP]
            if player.skill_state.get("antidote"):
                actions.append(ActionType.WITCH_SAVE)
            if player.skill_state.get("poison"):
                actions.append(ActionType.WITCH_POISON)
            return actions
        if state.phase == Phase.SPEECH:
            return [ActionType.SPEECH]
        if state.phase == Phase.VOTE:
            return [ActionType.VOTE, ActionType.SKIP]
        return [ActionType.SKIP]

    def validate_action(self, state: GameState, player_id: int, action: AgentAction) -> ActionValidationResult:
        allowed = self.allowed_actions_for_player(state, player_id)
        allowed_values = [item.value for item in allowed]
        if action.action_type not in allowed:
            return ActionValidationResult(
                ok=False,
                reason=f"{action.action_type.value} not allowed in {state.phase.value}",
                allowed_actions=allowed_values,
            )
        if action.action_type == ActionType.SKIP:
            return ActionValidationResult(ok=True, allowed_actions=allowed_values)
        if action.action_type == ActionType.SPEECH:
            if not action.speech:
                return ActionValidationResult(ok=False, reason="speech is required", allowed_actions=allowed_values)
            return ActionValidationResult(ok=True, allowed_actions=allowed_values)
        if action.action_type == ActionType.LAST_WORDS:
            if not action.speech:
                return ActionValidationResult(ok=False, reason="last words speech is required", allowed_actions=allowed_values)
            return ActionValidationResult(ok=True, allowed_actions=allowed_values)

        target_id = action.chosen_target()
        if target_id is None:
            return ActionValidationResult(ok=False, reason="target is required", allowed_actions=allowed_values)
        try:
            target = state.get_player(target_id)
        except KeyError:
            return ActionValidationResult(ok=False, reason="target does not exist", allowed_actions=allowed_values)

        actor = state.get_player(player_id)
        if action.action_type == ActionType.VOTE:
            if not target.alive:
                return ActionValidationResult(ok=False, reason="cannot vote dead player", allowed_actions=allowed_values)
            if target.id == actor.id:
                return ActionValidationResult(ok=False, reason="cannot vote self", allowed_actions=allowed_values)
        if action.action_type == ActionType.WEREWOLF_KILL:
            if not target.alive:
                return ActionValidationResult(ok=False, reason="cannot kill dead player", allowed_actions=allowed_values)
            if target.role == Role.WEREWOLF and not state.config.allow_wolf_self_kill:
                return ActionValidationResult(
                    ok=False,
                    reason="werewolf cannot kill teammate",
                    allowed_actions=allowed_values,
                )
        if action.action_type == ActionType.SEER_CHECK:
            if not target.alive and not state.config.allow_seer_check_dead:
                return ActionValidationResult(
                    ok=False,
                    reason="seer cannot check dead player",
                    allowed_actions=allowed_values,
                )
            checked = actor.skill_state.get("checked", [])
            if target.id in checked:
                return ActionValidationResult(ok=False, reason="seer cannot repeat check", allowed_actions=allowed_values)
        if action.action_type == ActionType.WITCH_SAVE:
            if not actor.skill_state.get("antidote"):
                return ActionValidationResult(ok=False, reason="antidote already used", allowed_actions=allowed_values)
            if target.id != state.night_target:
                return ActionValidationResult(
                    ok=False,
                    reason="witch can only save night victim",
                    allowed_actions=allowed_values,
                )
        if action.action_type == ActionType.WITCH_POISON:
            if not actor.skill_state.get("poison"):
                return ActionValidationResult(ok=False, reason="poison already used", allowed_actions=allowed_values)
            if not target.alive:
                return ActionValidationResult(ok=False, reason="cannot poison dead player", allowed_actions=allowed_values)
            if state.saved_target is not None and target.id == state.saved_target:
                return ActionValidationResult(
                    ok=False,
                    reason="cannot save and poison same target",
                    allowed_actions=allowed_values,
                )
        if action.action_type == ActionType.HUNTER_SHOOT:
            if actor.skill_state.get("shot_used") or not actor.skill_state.get("can_shoot"):
                return ActionValidationResult(ok=False, reason="hunter cannot shoot now", allowed_actions=allowed_values)
            if not target.alive:
                return ActionValidationResult(
                    ok=False,
                    reason="hunter cannot shoot dead player",
                    allowed_actions=allowed_values,
                )
            if target.id == actor.id:
                return ActionValidationResult(ok=False, reason="hunter cannot shoot self", allowed_actions=allowed_values)
        return ActionValidationResult(ok=True, allowed_actions=allowed_values)

    def majority_target(self, actions: list[AgentAction]) -> int | None:
        targets = [action.chosen_target() for action in actions if action.chosen_target() is not None]
        if not targets:
            return None
        counts = Counter(targets)
        top_target, top_count = counts.most_common(1)[0]
        if list(counts.values()).count(top_count) > 1:
            return None
        return int(top_target)

    def public_player_payload(self, player: PlayerState) -> dict:
        return {
            "id": player.id,
            "seat": player.seat,
            "name": player.name,
            "alive": player.alive,
            "is_human": player.is_human,
            "claim": player.claimed_role,
            "vote_target": player.vote_target,
        }
