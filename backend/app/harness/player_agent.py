from __future__ import annotations

from pydantic import BaseModel, Field

from app.game.state import AgentTrace, PlayerState

from .persona import PrivateMind, VirtualPlayerPersona, persona_for_player, persona_strategy_overlay


class PlayerAgentProfile(BaseModel):
    player_id: int
    name: str
    role: str
    strategy_version: str
    games_played: int = 0
    turns_observed: int = 0
    fallback_count: int = 0
    repair_count: int = 0
    speech_weight: float = 0.5
    vote_focus: float = 0.5
    risk_tolerance: float = 0.5
    personal_notes: list[str] = Field(default_factory=list)
    persona: VirtualPlayerPersona | None = None
    private_mind: PrivateMind | None = None

    @classmethod
    def from_player(cls, player: PlayerState) -> PlayerAgentProfile:
        persona, private_mind = persona_for_player(player.id)
        return cls(
            player_id=player.id,
            name=player.name,
            role=player.role.value,
            strategy_version=player.strategy_version,
            persona=persona,
            private_mind=private_mind,
        )

    def strategy_overlay(self) -> dict:
        if self.persona is None or self.private_mind is None:
            self.persona, self.private_mind = persona_for_player(self.player_id)
        overlay = persona_strategy_overlay(self.persona, self.private_mind, self.role)
        overlay["style"]["aggression"] = _clamp((float(overlay["style"]["aggression"]) + self.risk_tolerance) / 2)
        overlay["style"]["suspicion_threshold"] = _clamp(
            (float(overlay["style"]["suspicion_threshold"]) + self.vote_focus) / 2,
            0.25,
            0.85,
        )
        overlay["speech"]["accuse_strength"] = _clamp(
            (float(overlay["speech"]["accuse_strength"]) + self.speech_weight) / 2,
            0.2,
            0.9,
        )
        overlay["agent_evolution"] = {
            "turns_observed": self.turns_observed,
            "fallback_count": self.fallback_count,
            "repair_count": self.repair_count,
            "personal_notes": list(self.personal_notes[-6:]),
        }
        return overlay

    def legacy_learning_overlay(self) -> dict:
        return {
            "style": {
                "aggression": self.risk_tolerance,
                "suspicion_threshold": max(0.25, min(0.85, self.vote_focus)),
            },
            "speech": {
                "accuse_strength": max(0.2, min(0.9, self.speech_weight)),
            },
            "agent_evolution": {
                "turns_observed": self.turns_observed,
                "fallback_count": self.fallback_count,
                "repair_count": self.repair_count,
            },
        }

    def observe_input(self, formatted_input: dict) -> None:
        self.turns_observed += 1
        recent = formatted_input.get("perceive", [])[-3:]
        if recent:
            self.personal_notes = (self.personal_notes + [str(item)[:160] for item in recent])[-12:]

    def learn_from_trace(self, trace: AgentTrace) -> None:
        if trace.fallback_used:
            self.fallback_count += 1
            self.risk_tolerance = max(0.2, self.risk_tolerance - 0.04)
        if trace.repair_count:
            self.repair_count += trace.repair_count
            self.vote_focus = min(0.85, self.vote_focus + 0.03)
        if trace.phase.value == "speech":
            self.speech_weight = min(0.9, self.speech_weight + 0.01)
        if trace.phase.value == "vote":
            self.vote_focus = min(0.9, self.vote_focus + 0.01)


class PlayerAgentRegistry:
    def __init__(self) -> None:
        self.profiles: dict[int, PlayerAgentProfile] = {}

    def ensure(self, player: PlayerState, existing_profile: dict | None = None) -> PlayerAgentProfile:
        if player.id not in self.profiles:
            if existing_profile:
                profile = PlayerAgentProfile.model_validate(existing_profile)
                profile.role = player.role.value
                profile.strategy_version = player.strategy_version
                profile.name = player.name
                if profile.persona is None or profile.private_mind is None:
                    profile.persona, profile.private_mind = persona_for_player(player.id)
                self.profiles[player.id] = profile
            else:
                self.profiles[player.id] = PlayerAgentProfile.from_player(player)
        profile = self.profiles[player.id]
        profile.role = player.role.value
        profile.strategy_version = player.strategy_version
        profile.name = player.name
        return profile

    def export(self) -> dict[int, dict]:
        return {pid: profile.model_dump(mode="json") for pid, profile in self.profiles.items()}


def deep_merge_strategy(base: dict, overlay: dict) -> dict:
    merged = dict(base or {})
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge_strategy(merged[key], value)
        else:
            merged[key] = value
    return merged


def _clamp(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    return max(lower, min(upper, value))
