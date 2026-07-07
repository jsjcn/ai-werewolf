from __future__ import annotations

from enum import StrEnum
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from app.game.actions import ActionType, AgentAction
from app.game.context_projector import Observation

CONTRACT_VERSION = "agent-io/v1"


class ContractVisibility(StrEnum):
    PRIVATE_DECISION = "private_decision"
    PUBLIC_EXPRESSION = "public_expression"


class EvidenceVisibility(StrEnum):
    PUBLIC = "public"
    PRIVATE = "private"
    TEAM = "team"
    SYSTEM = "system"


class EvidenceRef(BaseModel):
    source: str
    visibility: EvidenceVisibility = EvidenceVisibility.PUBLIC
    player_id: int | None = None
    target_player_id: int | None = None
    day: int | None = None
    event_type: str | None = None
    ref_id: str | None = None
    summary: str = ""


class ActionRequest(BaseModel):
    requested_action: ActionType
    phase: str
    allowed_actions: list[str] = Field(default_factory=list)
    requires_public_expression: bool = False


class AgentInputEnvelope(BaseModel):
    contract_version: str = CONTRACT_VERSION
    envelope_id: str = Field(default_factory=lambda: str(uuid4()))
    visibility: ContractVisibility = ContractVisibility.PRIVATE_DECISION
    game_id: str
    player_id: int
    day: int
    phase: str
    action_request: ActionRequest
    public_observation: dict
    private_observation: dict = Field(default_factory=dict)
    role_extras: dict = Field(default_factory=dict)
    formatted_discussion_input: dict = Field(default_factory=dict)
    strategy_context: dict = Field(default_factory=dict)
    policy_context: dict = Field(default_factory=dict)

    @classmethod
    def from_runtime(
        cls,
        *,
        observation: Observation,
        preferred_action: ActionType,
        formatted_input: dict,
        strategy: dict,
        visibility: ContractVisibility = ContractVisibility.PRIVATE_DECISION,
    ) -> AgentInputEnvelope:
        return cls(
            visibility=visibility,
            game_id=observation.public.game_id,
            player_id=observation.private.self_player_id,
            day=observation.public.day,
            phase=observation.public.phase,
            action_request=ActionRequest(
                requested_action=preferred_action,
                phase=observation.public.phase,
                allowed_actions=list(observation.private.allowed_private_actions),
                requires_public_expression=preferred_action
                in {ActionType.SPEECH, ActionType.VOTE, ActionType.LAST_WORDS},
            ),
            public_observation=observation.public.model_dump(mode="json"),
            private_observation=observation.private.model_dump(mode="json"),
            role_extras=observation.role_extras.model_dump(mode="json"),
            formatted_discussion_input=formatted_input,
            strategy_context=strategy,
        )

    def public_expression_view(
        self,
        *,
        public_strategy: dict,
        approved_action: AgentAction,
        declassified_facts: dict,
    ) -> AgentInputEnvelope:
        return AgentInputEnvelope(
            visibility=ContractVisibility.PUBLIC_EXPRESSION,
            game_id=self.game_id,
            player_id=self.player_id,
            day=self.day,
            phase=self.phase,
            action_request=ActionRequest(
                requested_action=approved_action.action_type,
                phase=self.phase,
                allowed_actions=[approved_action.action_type.value],
                requires_public_expression=True,
            ),
            public_observation=dict(self.public_observation),
            private_observation={},
            role_extras={},
            formatted_discussion_input={},
            strategy_context=public_strategy,
            policy_context={
                "approved_action": approved_action.model_dump(mode="json"),
                "declassified_facts": declassified_facts,
                "isolation": "private_state_removed",
            },
        )

    def llm_payload(self) -> dict:
        return self.model_dump(mode="json")


class PrivateIntent(BaseModel):
    action_type: ActionType
    target_player_id: int | None = None
    vote_target: int | None = None
    skill_action: str | None = None
    confidence: float = 0.5
    rationale_summary: str = ""
    evidence_refs: list[EvidenceRef] = Field(default_factory=list)
    intent_tags: list[str] = Field(default_factory=list)


class PublicUtterancePlan(BaseModel):
    speech: str | None = None
    public_reason: str = ""
    focus_player_ids: list[int] = Field(default_factory=list)
    evidence_refs: list[EvidenceRef] = Field(default_factory=list)
    tone: str = ""
    claim_type: str = "none"


class ExecutableCommand(BaseModel):
    action_type: ActionType
    target_player_id: int | None = None
    vote_target: int | None = None
    skill_action: str | None = None

    @classmethod
    def from_action(cls, action: AgentAction) -> ExecutableCommand:
        return cls(
            action_type=action.action_type,
            target_player_id=action.target_player_id,
            vote_target=action.vote_target,
            skill_action=action.skill_action,
        )


class PolicyCheckResult(BaseModel):
    policy_name: str
    passed: bool
    severity: Literal["info", "warning", "error"] = "info"
    reason: str = ""
    repaired: bool = False


class AgentDecisionEnvelope(BaseModel):
    contract_version: str = CONTRACT_VERSION
    envelope_id: str = Field(default_factory=lambda: str(uuid4()))
    input_envelope_id: str
    game_id: str
    player_id: int
    day: int
    phase: str
    private_intent: PrivateIntent
    public_utterance: PublicUtterancePlan
    executable_command: ExecutableCommand
    policy_checks: list[PolicyCheckResult] = Field(default_factory=list)
    final_action: dict
    repair_count: int = 0
    fallback_used: bool = False

    @classmethod
    def from_action(
        cls,
        *,
        input_envelope: AgentInputEnvelope,
        action: AgentAction,
        policy_checks: list[PolicyCheckResult],
        repair_count: int,
        fallback_used: bool,
    ) -> AgentDecisionEnvelope:
        return cls(
            input_envelope_id=input_envelope.envelope_id,
            game_id=input_envelope.game_id,
            player_id=input_envelope.player_id,
            day=input_envelope.day,
            phase=input_envelope.phase,
            private_intent=PrivateIntent(
                action_type=action.action_type,
                target_player_id=action.target_player_id,
                vote_target=action.vote_target,
                skill_action=action.skill_action,
                confidence=action.confidence,
                rationale_summary=action.private_decision_summary,
                evidence_refs=_evidence_refs(action.evidence_refs, private=True),
                intent_tags=_intent_tags(action),
            ),
            public_utterance=PublicUtterancePlan(
                speech=action.speech,
                public_reason=action.public_reason,
                focus_player_ids=_focus_player_ids(action),
                evidence_refs=_evidence_refs(action.evidence_refs, private=False),
                tone="roleplay_consistent",
                claim_type=_claim_type(action),
            ),
            executable_command=ExecutableCommand.from_action(action),
            policy_checks=policy_checks,
            final_action=action.model_dump(mode="json"),
            repair_count=repair_count,
            fallback_used=fallback_used,
        )


def legality_policy_check(legality: dict, repairs: int) -> PolicyCheckResult:
    return PolicyCheckResult(
        policy_name="rule_executor.legality",
        passed=bool(legality.get("ok")),
        severity="info" if legality.get("ok") else "error",
        reason=str(legality.get("reason") or ""),
        repaired=repairs > 0,
    )


def public_isolation_policy_check(passed: bool, reason: str = "") -> PolicyCheckResult:
    return PolicyCheckResult(
        policy_name="agent_io.public_input_isolation",
        passed=passed,
        severity="info" if passed else "error",
        reason=reason,
    )


def teammate_vote_policy_check(passed: bool, reason: str = "") -> PolicyCheckResult:
    return PolicyCheckResult(
        policy_name="wolf_team.teammate_vote",
        passed=passed,
        severity="info" if passed else "warning",
        reason=reason,
        repaired=not passed,
    )


def _evidence_refs(refs: list[str], *, private: bool) -> list[EvidenceRef]:
    parsed = [_evidence_ref(ref) for ref in refs]
    if private:
        return parsed
    return [ref for ref in parsed if ref.visibility == EvidenceVisibility.PUBLIC]


def _evidence_ref(ref: str) -> EvidenceRef:
    visibility = EvidenceVisibility.PUBLIC
    if ref in {"wolf_team_memory", "wolf_chat", "own_check_history", "night_victim"}:
        visibility = EvidenceVisibility.PRIVATE
    elif ref in {"belief_graph", "policy", "schema_validator"}:
        visibility = EvidenceVisibility.SYSTEM
    elif ref in {"wolf_vote_plan"}:
        visibility = EvidenceVisibility.TEAM
    return EvidenceRef(source=ref, visibility=visibility, summary=ref.replace("_", " "))


def _focus_player_ids(action: AgentAction) -> list[int]:
    ids = [item for item in [action.target_player_id, action.vote_target] if item is not None]
    return sorted(set(int(item) for item in ids))


def _intent_tags(action: AgentAction) -> list[str]:
    tags = [action.action_type.value]
    if action.chosen_target() is not None:
        tags.append("targeted")
    if action.speech:
        tags.append("has_public_speech")
    return tags


def _claim_type(action: AgentAction) -> str:
    text = f"{action.speech or ''} {action.public_reason or ''}"
    for label in ("预言家", "女巫", "猎人", "平民"):
        if label in text:
            return label
    return "none"
