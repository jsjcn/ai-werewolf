from __future__ import annotations

from app.game.actions import ActionType, AgentAction
from app.game.context_projector import Observation

PUBLIC_ACTIONS = {ActionType.SPEECH, ActionType.VOTE, ActionType.LAST_WORDS}


class PublicActionIsolationPolicy:
    """Policy-as-code boundary between private reasoning and public expression.

    Private strategy can decide *what* to do. Public expression receives only the
    public table state plus explicitly declassified role facts, and may only
    verbalize the already-approved decision.
    """

    def is_public_action(self, action_type: ActionType) -> bool:
        return action_type in PUBLIC_ACTIONS

    def public_strategy(self, private_strategy: dict, observation: Observation) -> dict:
        speech_cfg = dict(private_strategy.get("speech") or {})
        roleplay = dict(private_strategy.get("roleplay") or {})
        virtual_player = dict(roleplay.get("virtual_player") or {})
        return {
            "speech": {
                "persona_name": speech_cfg.get("persona_name") or virtual_player.get("name"),
                "persona_nickname": speech_cfg.get("persona_nickname") or virtual_player.get("nickname"),
                "speaking_style": speech_cfg.get("speaking_style") or virtual_player.get("speaking_style", []),
                "signature_phrases": speech_cfg.get("signature_phrases")
                or virtual_player.get("signature_phrases", []),
                "table_habits": speech_cfg.get("table_habits") or virtual_player.get("table_habits", []),
                "public_image": speech_cfg.get("public_image") or virtual_player.get("public_image"),
            },
            "roleplay": {
                "mode": "public_expression_only",
                "virtual_player": {
                    key: virtual_player.get(key)
                    for key in (
                        "name",
                        "nickname",
                        "age",
                        "occupation",
                        "public_image",
                        "speaking_style",
                        "signature_phrases",
                        "table_habits",
                        "avatar_hint",
                    )
                    if key in virtual_player
                },
            },
            "declassified_facts": self.declassified_facts(observation),
        }

    def declassified_facts(self, observation: Observation) -> dict:
        role = observation.private.self_role
        facts: dict = {"self_player_id": observation.private.self_player_id}
        if role == "seer":
            facts["own_claimable_role"] = "seer"
            facts["own_check_history"] = observation.role_extras.own_check_history
            facts["latest_check_result"] = observation.role_extras.latest_check_result
        elif role == "witch":
            facts["own_claimable_role"] = "witch"
            facts["own_skill_state"] = {
                "antidote_available": observation.role_extras.antidote_available,
                "poison_available": observation.role_extras.poison_available,
            }
        elif role == "hunter":
            facts["own_claimable_role"] = "hunter"
            facts["can_shoot_when_dead"] = observation.role_extras.can_shoot_when_dead
        elif role == "villager":
            facts["own_claimable_role"] = "villager"
        else:
            facts["own_claimable_role"] = None
        return facts

    def public_directive(self, private_seed: AgentAction) -> dict:
        return {
            "approved_action_type": private_seed.action_type.value,
            "approved_target_player_id": private_seed.target_player_id,
            "approved_vote_target": private_seed.vote_target,
            "confidence": private_seed.confidence,
            "instruction": (
                "Only verbalize this approved public action from public facts. "
                "Do not change the target. Do not infer hidden identities."
            ),
        }

    def validate_public_response(self, private_seed: AgentAction, candidate: AgentAction) -> tuple[bool, str]:
        if candidate.action_type != private_seed.action_type:
            return False, "public response changed action_type"
        if private_seed.action_type == ActionType.VOTE:
            approved = private_seed.chosen_target()
            proposed = candidate.chosen_target()
            if proposed is not None and proposed != approved:
                return False, f"public response changed vote target from P{approved} to P{proposed}"
        return True, ""

    def merge_public_response(self, private_seed: AgentAction, public_response: AgentAction) -> AgentAction:
        merged = private_seed.model_copy(deep=True)
        if private_seed.action_type in {ActionType.SPEECH, ActionType.LAST_WORDS}:
            merged.speech = public_response.speech or private_seed.speech
            merged.public_reason = public_response.public_reason or private_seed.public_reason
        elif private_seed.action_type == ActionType.VOTE:
            merged.public_reason = (
                public_response.public_reason
                or public_response.speech
                or private_seed.public_reason
            )
        merged.evidence_refs = public_response.evidence_refs or private_seed.evidence_refs
        merged.risk_assessment = public_response.risk_assessment or private_seed.risk_assessment
        merged.expected_team_benefit = public_response.expected_team_benefit or private_seed.expected_team_benefit
        merged.confidence = max(private_seed.confidence, min(public_response.confidence, 1.0))
        return merged
