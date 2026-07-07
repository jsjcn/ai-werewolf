from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from .actions import AgentAction
from .events import GameEvent
from .memory import PlayerPrivateMemory, PublicMemory, WolfTeamMemory
from .phases import Phase
from .roles import Faction, Role, faction_for_role


class PlayerState(BaseModel):
    id: int
    seat: int
    name: str
    role: Role
    faction: Faction
    alive: bool = True
    is_human: bool = False
    strategy_version: str = "v0_baseline"
    claimed_role: str | None = None
    vote_target: int | None = None
    death_reason: str | None = None
    private_results: list[dict] = Field(default_factory=list)
    action_history: list[dict] = Field(default_factory=list)
    skill_state: dict = Field(default_factory=dict)

    @classmethod
    def create(cls, player_id: int, role: Role, is_human: bool = False) -> PlayerState:
        skill_state: dict = {}
        if role == Role.WITCH:
            skill_state = {"antidote": True, "poison": True}
        if role == Role.HUNTER:
            skill_state = {"can_shoot": False, "shot_used": False}
        if role == Role.SEER:
            skill_state = {"checked": []}
        return cls(
            id=player_id,
            seat=player_id,
            name=f"P{player_id}",
            role=role,
            faction=faction_for_role(role),
            is_human=is_human,
            skill_state=skill_state,
        )


class GameConfig(BaseModel):
    num_players: int = 6
    seed: int = 20260522
    win_condition_mode: Literal[
        "kill_all_wolves", "wolves_equal_or_outnumber", "slaughter_side"
    ] = "wolves_equal_or_outnumber"
    hunter_can_shoot_when_poisoned: bool = False
    allow_wolf_self_kill: bool = False
    allow_seer_check_dead: bool = False
    tie_policy: Literal["no_exile", "random_pk"] = "no_exile"
    max_days: int = 8
    use_llm: bool = False
    strategy_version: str = "v0_baseline"
    discussion_timeout_seconds: int = 60
    discussion_retry_count: int = 1
    max_speech_chars: int = 240
    max_wolf_discussion_rounds: int = 4


class AgentTrace(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    game_id: str
    player_id: int
    day: int
    phase: Phase
    observation_json: dict
    prompt_summary: str
    raw_model_output: str
    parsed_action: AgentAction
    repair_count: int = 0
    legality_result: dict = Field(default_factory=dict)
    fallback_used: bool = False
    input_contract: dict = Field(default_factory=dict)
    decision_contract: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class GameState(BaseModel):
    game_id: str = Field(default_factory=lambda: str(uuid4()))
    status: Literal["created", "running", "finished"] = "created"
    config: GameConfig = Field(default_factory=GameConfig)
    day: int = 0
    phase: Phase = Phase.SETUP
    players: list[PlayerState] = Field(default_factory=list)
    events: list[GameEvent] = Field(default_factory=list)
    traces: list[AgentTrace] = Field(default_factory=list)

    # Legacy fields - kept for backward compatibility
    public_speeches: list[dict] = Field(default_factory=list)
    public_votes: list[dict] = Field(default_factory=list)
    public_claims: list[dict] = Field(default_factory=list)
    announced_deaths: list[int] = Field(default_factory=list)
    seer_results: list[dict] = Field(default_factory=list)
    wolf_team_private_chat: list[dict] = Field(default_factory=list)
    wolf_team_memory: dict = Field(default_factory=dict)

    # New memory system
    public_memory: PublicMemory = Field(default_factory=PublicMemory)
    player_memories: dict[int, PlayerPrivateMemory] = Field(default_factory=dict)
    wolf_team_memory_v2: WolfTeamMemory | None = None

    night_target: int | None = None
    saved_target: int | None = None
    poisoned_target: int | None = None
    exile_target: int | None = None
    current_speaker: int | None = None
    speech_index: int = 0
    vote_index: int = 0
    winner: Faction | None = None
    winner_reason: str = ""
    rounds: int = 0
    belief: dict = Field(default_factory=dict)
    agent_profiles: dict[int, dict] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def get_player(self, player_id: int) -> PlayerState:
        for player in self.players:
            if player.id == player_id:
                return player
        msg = f"unknown player id {player_id}"
        raise KeyError(msg)

    def alive_players(self) -> list[PlayerState]:
        return [player for player in self.players if player.alive]

    def dead_players(self) -> list[PlayerState]:
        return [player for player in self.players if not player.alive]

    def alive_wolves(self) -> list[PlayerState]:
        return [p for p in self.players if p.alive and p.faction == Faction.WOLF]

    def alive_good(self) -> list[PlayerState]:
        return [p for p in self.players if p.alive and p.faction == Faction.GOOD]

    def mark_updated(self) -> None:
        self.updated_at = datetime.now(UTC)
