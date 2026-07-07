"""
Memory system for AI Werewolf game.

This module implements a three-layer memory architecture:
1. PublicMemory: Information visible to all players
2. PlayerPrivateMemory: Private information for each individual player
3. WolfTeamMemory: Shared information among werewolf team members

The memory system ensures strict information isolation based on player roles.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class PublicSpeechMemory(BaseModel):
    """Record of a public speech made during the game."""

    day: int
    phase: str
    speaker_id: int
    content: str
    referenced_players: list[int] = Field(default_factory=list)
    created_at: str | None = None


class PublicVoteMemory(BaseModel):
    """Record of a public vote cast during the game."""

    day: int
    voter_id: int
    target_id: int
    reason: str | None = None


class PublicDeathMemory(BaseModel):
    """Record of a player death that is publicly announced."""

    day: int
    player_id: int
    public_reason: str | None = None


class PublicEventMemory(BaseModel):
    """Record of a public game event."""

    day: int
    event_type: str
    payload: dict = Field(default_factory=dict)


class RevealedClaimMemory(BaseModel):
    """Record of a player publicly claiming a role or revealing information."""

    day: int
    player_id: int
    claim_type: str  # e.g., "role_claim", "seer_result", "witch_action"
    claim_content: str
    related_player_id: int | None = None


class PublicSuspicionNote(BaseModel):
    """Record of publicly expressed suspicion between players."""

    day: int
    source_player_id: int
    target_player_id: int
    reason: str
    score_delta: float = 0.0


class PublicMemory(BaseModel):
    """
    Global public memory visible to all players.

    Contains only information that has been publicly revealed during the game,
    such as speeches, votes, deaths, and public claims.

    MUST NOT contain:
    - Night action results
    - Werewolf teammate information
    - Witch potion usage (unless publicly revealed)
    - Seer check results (unless publicly claimed)
    - Wolf team discussions
    - Any hidden identity or private information
    """

    speeches: list[PublicSpeechMemory] = Field(default_factory=list)
    votes: list[PublicVoteMemory] = Field(default_factory=list)
    deaths: list[PublicDeathMemory] = Field(default_factory=list)
    public_events: list[PublicEventMemory] = Field(default_factory=list)
    revealed_claims: list[RevealedClaimMemory] = Field(default_factory=list)
    suspicion_notes: list[PublicSuspicionNote] = Field(default_factory=list)
    day_discussion_history: list[str] = Field(default_factory=list)


class PlayerPrivateMemory(BaseModel):
    """
    Private memory for an individual player.

    Each player has their own private memory that only they can access.
    Contains role-specific information, private observations, and personal strategy.

    This memory is isolated from other players and should not be included
    in public expression prompts.
    """

    player_id: int
    role: str
    camp: str
    private_notes: list[str] = Field(default_factory=list)
    skill_history: list[dict] = Field(default_factory=list)
    private_observations: list[dict] = Field(default_factory=list)
    action_history: list[dict] = Field(default_factory=list)
    suspicion_scores: dict[int, float] = Field(default_factory=dict)
    trusted_players: list[int] = Field(default_factory=list)
    suspected_players: list[int] = Field(default_factory=list)
    planned_strategy: str | None = None
    last_private_intent: str | None = None
    role_specific: dict = Field(default_factory=dict)
    """
    role_specific can contain:

    For Seer:
    - seer_check_history: list[dict] with fields:
        - target_id: int
        - result: str (e.g., "werewolf", "good")
        - day: int
        - revealed: bool (whether publicly claimed)

    For Witch:
    - witch_potion_state: dict with fields:
        - antidote_used: bool
        - poison_used: bool
        - antidote_target: int | None
        - poison_target: int | None
        - antidote_day: int | None
        - poison_day: int | None

    For Hunter:
    - hunter_shot_state: dict with fields:
        - can_shoot: bool
        - shot_used: bool
        - shot_target: int | None
        - shot_day: int | None

    For Werewolf:
    - disguise_strategy: str
    - speech_plan: str
    - suspected_power_roles: dict[int, float]
    """


class WolfTeamMemory(BaseModel):
    """
    Shared memory for the werewolf team.

    Only accessible by werewolf players during their private decision-making.
    Contains team coordination information, night discussion history, and shared strategy.

    STRICT REQUIREMENTS:
    - Must NOT be included in any public expression prompts
    - Non-werewolf players must NOT have access to this memory
    - Werewolf public speeches must NOT directly reference this memory
    - All public expressions must be sanitized through PublicActionIsolationPolicy
    - Public reasons must only reference public information
    """

    wolf_ids: list[int]
    teammate_status: dict[int, str] = Field(default_factory=dict)
    night_discussion_history: list[dict] = Field(default_factory=list)
    preferred_kill_target: int | None = None
    previous_kill_targets: list[int] = Field(default_factory=list)
    suspected_power_roles: dict[int, float] = Field(default_factory=dict)
    daytime_vote_plan: dict | None = None
    fake_claim_plan: dict | None = None
    teammate_protection_plan: dict | None = None
    bussing_allowed: bool = False
    public_suspicion_map: dict[int, float] = Field(default_factory=dict)
    consensus_state: dict | None = None
