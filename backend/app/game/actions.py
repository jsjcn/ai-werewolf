from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class ActionType(StrEnum):
    SPEECH = "speech"
    VOTE = "vote"
    WEREWOLF_KILL = "werewolf_kill"
    SEER_CHECK = "seer_check"
    WITCH_SAVE = "witch_save"
    WITCH_POISON = "witch_poison"
    HUNTER_SHOOT = "hunter_shoot"
    LAST_WORDS = "last_words"
    SKIP = "skip"


class AgentAction(BaseModel):
    action_type: ActionType
    target_player_id: int | None = None
    speech: str | None = None
    vote_target: int | None = None
    skill_action: str | None = None
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    public_reason: str = ""
    private_decision_summary: str = ""
    evidence_refs: list[str] = Field(default_factory=list)
    risk_assessment: str = ""
    expected_team_benefit: str = ""

    def chosen_target(self) -> int | None:
        if self.action_type == ActionType.VOTE:
            return self.vote_target if self.vote_target is not None else self.target_player_id
        return self.target_player_id


class ActionValidationResult(BaseModel):
    ok: bool
    reason: str = ""
    allowed_actions: list[str] = Field(default_factory=list)

