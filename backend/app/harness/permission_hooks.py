from __future__ import annotations

from app.game.actions import AgentAction
from app.game.context_projector import Observation
from app.game.public_safety import PublicSafetyGuard


class PermissionHooks:
    def __init__(self) -> None:
        self.public_guard = PublicSafetyGuard()

    def action_mentions_forbidden_identity(self, action: AgentAction, observation: Observation) -> bool:
        text = " ".join(
            [
                action.speech or "",
                action.public_reason or "",
            ]
        ).lower()
        forbidden = ["wolf teammate", "private_payload", "hidden role list", "完整隐藏身份表"]
        if any(token in text for token in forbidden):
            return True
        if action.public_reason:
            _, leaked_reason, _ = self.public_guard.sanitize_public_text(
                action.public_reason,
                actor_role=observation.private.self_role,
                action_type=action.action_type,
                target_id=action.chosen_target(),
                field="public_reason",
            )
            if leaked_reason:
                return True
        if action.speech and action.action_type.value in {"speech", "last_words"}:
            _, leaked_speech, _ = self.public_guard.sanitize_public_text(
                action.speech,
                actor_role=observation.private.self_role,
                action_type=action.action_type,
                target_id=action.chosen_target(),
                field="speech",
            )
            return leaked_speech
        return False
