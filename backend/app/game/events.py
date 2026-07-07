from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field

from .phases import Phase


class EventType(StrEnum):
    GAME_CREATED = "game_created"
    PHASE_CHANGED = "phase_changed"
    ACTION_PROPOSED = "action_proposed"
    ACTION_REPAIRED = "action_repaired"
    ACTION_FALLBACK = "action_fallback"
    NIGHT_KILL_SELECTED = "night_kill_selected"
    SEER_CHECKED = "seer_checked"
    WITCH_USED_MEDICINE = "witch_used_medicine"
    PLAYER_DIED = "player_died"
    LAST_WORDS_SPOKEN = "last_words_spoken"
    DAY_ANNOUNCED = "day_announced"
    SPEECH_ADDED = "speech_added"
    VOTE_CAST = "vote_cast"
    PLAYER_EXILED = "player_exiled"
    HUNTER_SHOT = "hunter_shot"
    BELIEF_GRAPH_UPDATED = "belief_graph_updated"
    GAME_ENDED = "game_ended"
    EVALUATION_UPDATED = "evaluation_updated"
    EVOLUTION_UPDATED = "evolution_updated"


class GameEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    game_id: str
    day: int
    phase: Phase
    event_type: EventType
    actor_id: int | None = None
    target_id: int | None = None
    payload: dict = Field(default_factory=dict)
    public_payload: dict = Field(default_factory=dict)
    private_payload: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

