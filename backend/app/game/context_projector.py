from __future__ import annotations

from pydantic import BaseModel, Field

from app.strategy.strategy_loader import StrategyLoader

from .events import EventType, GameEvent
from .memory import PlayerPrivateMemory, PublicMemory, WolfTeamMemory
from .phases import Phase
from .roles import Role
from .rules import RuleExecutor
from .state import GameState

PUBLIC_ACTOR_TARGET_EVENTS = {
    EventType.SPEECH_ADDED,
    EventType.VOTE_CAST,
    EventType.PLAYER_EXILED,
    EventType.PLAYER_DIED,
    EventType.LAST_WORDS_SPOKEN,
    EventType.HUNTER_SHOT,
    EventType.DAY_ANNOUNCED,
    EventType.GAME_ENDED,
}


class PublicPlayerView(BaseModel):
    id: int
    seat: int
    name: str
    alive: bool
    is_human: bool
    claim: str | None = None
    vote_target: int | None = None


class PublicObservation(BaseModel):
    game_id: str
    day: int
    phase: str
    alive_players: list[PublicPlayerView]
    dead_players_public: list[PublicPlayerView]
    public_speeches: list[dict]
    public_votes: list[dict]
    public_claims: list[dict]
    announced_deaths: list[int]
    current_speaker: int | None
    available_public_actions: list[str]
    public_timeline: list[dict]
    # New memory system view
    public_memory_view: PublicMemory | None = None


class PrivateObservation(BaseModel):
    self_player_id: int
    self_role: str
    self_faction: str
    self_alive: bool
    own_action_history: list[dict]
    own_skill_state: dict
    private_results: list[dict]
    allowed_private_actions: list[str]
    # New memory system view
    private_memory_view: PlayerPrivateMemory | None = None


class RoleExtraObservation(BaseModel):
    wolf_teammates: list[int] = Field(default_factory=list)
    wolf_team_private_chat: list[dict] = Field(default_factory=list)
    wolf_team_memory: dict = Field(default_factory=dict)
    wolf_vote_plan: dict = Field(default_factory=dict)
    night_kill_candidates: list[int] = Field(default_factory=list)
    own_check_history: list[dict] = Field(default_factory=list)
    latest_check_result: dict | None = None
    current_night_victim: int | None = None
    antidote_available: bool | None = None
    poison_available: bool | None = None
    can_shoot_when_dead: bool | None = None
    valid_shoot_targets: list[int] = Field(default_factory=list)
    # New memory system view
    team_memory_view: WolfTeamMemory | None = None


class Observation(BaseModel):
    public: PublicObservation
    private: PrivateObservation
    role_extras: RoleExtraObservation


class ContextProjector:
    def __init__(self, rules: RuleExecutor | None = None) -> None:
        self.rules = rules or RuleExecutor()

    def project(self, state: GameState, player_id: int) -> Observation:
        player = state.get_player(player_id)
        public_actions = ["speech", "vote"] if state.phase in {Phase.SPEECH, Phase.VOTE} else []
        public_timeline = [
            {
                "id": event.id,
                "day": event.day,
                "phase": event.phase.value,
                "event_type": event.event_type.value,
                "actor_id": event.actor_id if event.event_type in PUBLIC_ACTOR_TARGET_EVENTS else None,
                "target_id": event.target_id if event.event_type in PUBLIC_ACTOR_TARGET_EVENTS else None,
                "public_payload": event.public_payload,
            }
            for event in state.events
            if event.public_payload
        ]
        public = PublicObservation(
            game_id=state.game_id,
            day=state.day,
            phase=state.phase.value,
            alive_players=[
                PublicPlayerView(**self.rules.public_player_payload(p)) for p in state.alive_players()
            ],
            dead_players_public=[
                PublicPlayerView(**self.rules.public_player_payload(p)) for p in state.dead_players()
            ],
            public_speeches=list(state.public_speeches),
            public_votes=list(state.public_votes),
            public_claims=list(state.public_claims),
            announced_deaths=list(state.announced_deaths),
            current_speaker=state.current_speaker,
            available_public_actions=public_actions,
            public_timeline=public_timeline,
            public_memory_view=state.public_memory,  # All players can see public memory
        )
        allowed = self.rules.allowed_actions_for_player(state, player_id)

        # Get player's private memory view
        private_memory_view = state.player_memories.get(player_id)

        private = PrivateObservation(
            self_player_id=player.id,
            self_role=player.role.value,
            self_faction=player.faction.value,
            self_alive=player.alive,
            own_action_history=list(player.action_history),
            own_skill_state=dict(player.skill_state),
            private_results=list(player.private_results),
            allowed_private_actions=[action.value for action in allowed],
            private_memory_view=private_memory_view,  # Only this player can see their private memory
        )
        extras = RoleExtraObservation()
        if player.role == Role.WEREWOLF:
            extras.wolf_teammates = [
                p.id for p in state.players if p.role == Role.WEREWOLF and p.id != player.id
            ]
            extras.wolf_team_private_chat = list(state.wolf_team_private_chat)
            extras.wolf_team_memory = dict(state.wolf_team_memory)
            extras.wolf_vote_plan = dict(
                state.wolf_team_memory.get("last_vote_plan")
                or state.wolf_team_memory.get("team_plan", {}).get("vote")
                or {}
            )
            extras.night_kill_candidates = [
                p.id for p in state.alive_players() if p.role != Role.WEREWOLF or state.config.allow_wolf_self_kill
            ]
            # Only werewolves can see wolf team memory
            extras.team_memory_view = state.wolf_team_memory_v2
        elif player.role == Role.SEER:
            checks = [item for item in state.seer_results if item["seer_id"] == player.id]
            extras.own_check_history = checks
            extras.latest_check_result = checks[-1] if checks else None
        elif player.role == Role.WITCH:
            extras.current_night_victim = state.night_target if state.phase == Phase.WITCH_ACTION else None
            extras.antidote_available = bool(player.skill_state.get("antidote"))
            extras.poison_available = bool(player.skill_state.get("poison"))
        elif player.role == Role.HUNTER:
            extras.can_shoot_when_dead = bool(player.skill_state.get("can_shoot"))
            extras.valid_shoot_targets = [p.id for p in state.alive_players() if p.id != player.id]
        return Observation(public=public, private=private, role_extras=extras)


def serialize_for_frontend(state: GameState, reveal_hidden: bool = False) -> dict:
    players = []
    strategy_loader = StrategyLoader()
    for player in state.players:
        payload = {
            "id": player.id,
            "seat": player.seat,
            "name": player.name,
            "alive": player.alive,
            "is_human": player.is_human,
            "strategy_version": player.strategy_version,
            "claimed_role": player.claimed_role,
            "vote_target": player.vote_target,
            "death_reason": player.death_reason,
        }
        if reveal_hidden:
            payload["role"] = player.role.value
            payload["faction"] = player.faction.value
            strategy = strategy_loader.load_role(player.role.value, player.strategy_version)
            if not strategy:
                strategy = strategy_loader.load_role(player.role.value)
            payload["strategy"] = strategy
        players.append(payload)
    event_payloads = []
    for event in state.events:
        event_payloads.append(_serialize_event_for_frontend(event, reveal_hidden))

    return {
        "game_id": state.game_id,
        "status": state.status,
        "day": state.day,
        "phase": state.phase.value,
        "winner": state.winner.value if state.winner else None,
        "winner_reason": state.winner_reason,
        "players": players,
        "events": event_payloads,
        "speeches": state.public_speeches,
        "votes": state.public_votes,
        "wolf_chat": list(state.wolf_team_private_chat) if reveal_hidden else [],
        "wolf_team_memory": dict(state.wolf_team_memory) if reveal_hidden else {},
        "belief": state.belief,
        "agent_profiles": _serialize_agent_profiles_for_frontend(state.agent_profiles, reveal_hidden),
        "agent_traces": [
            {
                "player_id": trace.player_id,
                "day": trace.day,
                "phase": trace.phase.value,
                "formatted_input": trace.observation_json.get("formatted_discussion_input", {}),
                "action": trace.parsed_action.model_dump(mode="json"),
                "input_contract": trace.input_contract,
                "decision_contract": trace.decision_contract,
                "fallback_used": trace.fallback_used,
                "repair_count": trace.repair_count,
            }
            for trace in state.traces[-80:]
        ] if reveal_hidden else [],
    }


def _serialize_event_for_frontend(event: GameEvent, reveal_hidden: bool) -> dict:
    dumped = event.model_dump(mode="json")
    if reveal_hidden:
        merged = dict(dumped.get("public_payload") or {})
        merged.update(event.private_payload or {})
        merged.update(event.payload or {})
        dumped["public_payload"] = merged
        return dumped
    dumped.pop("payload", None)
    dumped.pop("private_payload", None)
    if event.event_type not in PUBLIC_ACTOR_TARGET_EVENTS:
        dumped["actor_id"] = None
        dumped["target_id"] = None
    return dumped


def _serialize_agent_profiles_for_frontend(agent_profiles: dict[int, dict], reveal_hidden: bool) -> dict:
    if reveal_hidden:
        return agent_profiles
    public_profiles = {}
    for player_id, profile in agent_profiles.items():
        persona = dict(profile.get("persona") or {})
        public_profiles[player_id] = {
            "player_id": profile.get("player_id", player_id),
            "name": profile.get("name"),
            "turns_observed": profile.get("turns_observed", 0),
            "fallback_count": profile.get("fallback_count", 0),
            "persona": {
                "name": persona.get("name"),
                "nickname": persona.get("nickname"),
                "age": persona.get("age"),
                "occupation": persona.get("occupation"),
                "public_image": persona.get("public_image"),
                "speaking_style": persona.get("speaking_style", []),
                "signature_phrases": persona.get("signature_phrases", []),
                "table_habits": persona.get("table_habits", []),
                "avatar_hint": persona.get("avatar_hint"),
            },
        }
    return public_profiles
