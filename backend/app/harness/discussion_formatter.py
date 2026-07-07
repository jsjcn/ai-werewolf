from __future__ import annotations

from app.game.events import EventType
from app.game.roles import Role
from app.game.state import GameState


class DiscussionFormatter:
    """Builds judge-style perceive/interact messages for one player agent."""

    def format_for_agent(self, state: GameState, player_id: int, interaction_type: str) -> dict:
        player = state.get_player(player_id)
        perceive = []
        if state.day == 0:
            message = ""
            if player.role == Role.WEREWOLF:
                teammates = [p.name for p in state.players if p.role == Role.WEREWOLF and p.id != player.id]
                message = f"你的狼人队友是: {','.join(teammates)}"
            perceive.append({"status": "start", "name": "system", "message": message})

        perceive.append(
            {
                "status": "status",
                "name": "system",
                "message": f"第{state.day}天，当前阶段: {state.phase.value}",
            }
        )
        for event in state.events[-80:]:
            msg = self._event_to_perceive(state, player_id, event)
            if msg:
                perceive.append(msg)

        return {
            "agent": {
                "player_id": player.id,
                "name": player.name,
                "role": player.role.value,
                "strategy_version": player.strategy_version,
            },
            "perceive": perceive,
            "interact": self._interact_request(state, player_id, interaction_type),
            "constraints": {
                "max_speech_chars": state.config.max_speech_chars,
                "timeout_seconds": state.config.discussion_timeout_seconds,
                "retry_count": state.config.discussion_retry_count,
                "output_must_be_json": True,
            },
        }

    def _event_to_perceive(self, state: GameState, player_id: int, event) -> dict | None:
        if event.event_type == EventType.NIGHT_KILL_SELECTED:
            player = state.get_player(player_id)
            if player.role == Role.WEREWOLF:
                target = event.private_payload.get("wolf_target")
                return {"status": "skill_result", "name": f"P{target}", "message": f"狼队选择击杀 P{target}"}
            return {"status": "night", "name": "system", "message": "夜晚行动已结算"}
        if event.event_type == EventType.SEER_CHECKED:
            if event.actor_id == player_id:
                result = event.private_payload.get("result")
                target = event.private_payload.get("target_id")
                label = "狼人" if result == "wolf" else "好人"
                return {"status": "skill_result", "name": f"P{target}", "message": f"P{target} 是{label}"}
            return None
        if event.event_type == EventType.WITCH_USED_MEDICINE:
            if event.actor_id == player_id:
                medicine = event.private_payload.get("medicine")
                target = event.private_payload.get("target_id")
                verb = "救了" if medicine == "antidote" else "毒了"
                return {"status": "skill_result", "name": f"P{target}", "message": f"女巫{verb}P{target}"}
            return None
        if event.event_type == EventType.DAY_ANNOUNCED:
            return {
                "status": "night_info",
                "name": "system",
                "message": f"夜间死亡: {event.public_payload.get('announced_deaths', [])}",
            }
        if event.event_type == EventType.SPEECH_ADDED:
            if event.actor_id == player_id:
                return None
            return {
                "status": "discuss",
                "name": f"P{event.actor_id}",
                "message": event.public_payload.get("speech", ""),
            }
        if event.event_type == EventType.LAST_WORDS_SPOKEN:
            if event.actor_id == player_id:
                return None
            return {
                "status": "last_words",
                "name": f"P{event.actor_id}",
                "message": event.public_payload.get("speech", ""),
            }
        if event.event_type == EventType.VOTE_CAST:
            return {
                "status": "vote",
                "name": f"P{event.actor_id}",
                "message": f"P{event.actor_id} 投给 P{event.target_id}",
            }
        if event.event_type == EventType.PLAYER_EXILED:
            return {
                "status": "vote_result",
                "name": f"P{event.target_id}",
                "message": f"P{event.target_id} 被放逐",
            }
        if event.event_type == EventType.GAME_ENDED:
            return {
                "status": "result",
                "name": "system",
                "message": f"{event.public_payload.get('winner')} 阵营获胜: {event.public_payload.get('reason')}",
            }
        return None

    def _interact_request(self, state: GameState, player_id: int, interaction_type: str) -> dict:
        alive_names = ",".join(f"P{p.id}" for p in state.alive_players() if p.id != player_id)
        if interaction_type == "speech":
            return {
                "status": "discuss",
                "message": "请根据已格式化的讨论和发言，给出本轮公开发言。",
                "result_field": "speech",
            }
        if interaction_type == "vote":
            return {
                "status": "vote",
                "message": alive_names,
                "result_field": "vote_target",
            }
        if interaction_type == "last_words":
            return {
                "status": "last_words",
                "message": "你即将出局，请留下遗言。",
                "result_field": "speech",
            }
        if interaction_type == "wolf_speech":
            return {
                "status": "wolf_speech",
                "message": "请向狼人队友发送夜间交流策略。",
                "result_field": "speech",
            }
        if interaction_type == "skill":
            return {
                "status": "skill",
                "message": alive_names,
                "result_field": "skillTargetPlayer",
            }
        return {"status": interaction_type, "message": alive_names}

