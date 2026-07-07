from __future__ import annotations

import random
import re
from collections import Counter
from datetime import UTC, datetime

from app.belief.graph import BeliefEdge, BeliefNode, SocialBeliefGraph
from app.game.actions import ActionType
from app.game.events import EventType, GameEvent
from app.game.memory import PlayerPrivateMemory, PublicMemory, WolfTeamMemory
from app.game.phases import Phase
from app.game.public_safety import PublicSafetyGuard, compress_public_speech
from app.game.roles import STANDARD_6P_ROLES, STANDARD_9P_ROLES, Faction, Role
from app.game.rules import RuleExecutor
from app.game.state import GameConfig, GameState, PlayerState
from app.game.win_condition import evaluate_winner
from app.harness.agent_runner import AgentRunner
from app.strategy.strategy_loader import StrategyLoader


class WerewolfEngine:
    def __init__(
        self,
        config: GameConfig | None = None,
        agent_runner: AgentRunner | None = None,
    ) -> None:
        self.config = config or GameConfig()
        self.rng = random.Random(self.config.seed)
        self.rules = RuleExecutor()
        self.agent_runner = agent_runner or AgentRunner(self.rules, self.rng)
        self.belief = SocialBeliefGraph()
        self.strategy_loader = StrategyLoader()
        self.public_guard = PublicSafetyGuard()

    def setup_game(self, human_player_ids: set[int] | None = None) -> GameState:
        human_player_ids = human_player_ids or set()
        roles = list(STANDARD_6P_ROLES if self.config.num_players == 6 else STANDARD_9P_ROLES)
        self.rng.shuffle(roles)
        players = [
            PlayerState.create(i + 1, role, is_human=(i + 1 in human_player_ids))
            for i, role in enumerate(roles)
        ]
        for player in players:
            player.strategy_version = self.config.strategy_version
        state = GameState(config=self.config, players=players, status="running")

        # Initialize memory system
        state.public_memory = PublicMemory()

        # Initialize player private memories
        wolf_ids = []
        for player in players:
            role_specific = {}
            if player.role == Role.SEER:
                role_specific["seer_check_history"] = []
            elif player.role == Role.WITCH:
                role_specific["witch_potion_state"] = {
                    "antidote_used": False,
                    "poison_used": False,
                    "antidote_target": None,
                    "poison_target": None,
                    "antidote_day": None,
                    "poison_day": None,
                }
            elif player.role == Role.HUNTER:
                role_specific["hunter_shot_state"] = {
                    "can_shoot": False,
                    "shot_used": False,
                    "shot_target": None,
                    "shot_day": None,
                }
            elif player.role == Role.WEREWOLF:
                wolf_ids.append(player.id)
                role_specific["disguise_strategy"] = ""
                role_specific["speech_plan"] = ""
                role_specific["suspected_power_roles"] = {}

            state.player_memories[player.id] = PlayerPrivateMemory(
                player_id=player.id,
                role=player.role.value,
                camp=player.faction.value,
                role_specific=role_specific,
            )

        # Initialize wolf team memory if there are wolves
        if wolf_ids:
            state.wolf_team_memory_v2 = WolfTeamMemory(wolf_ids=wolf_ids)

        for player in players:
            self.belief.ensure_player(player.id, player.alive)
        state.belief = self.belief.as_public_dict()
        self._add_event(
            state,
            EventType.GAME_CREATED,
            payload={"roles": {p.id: p.role.value for p in players}},
            public_payload={"num_players": len(players)},
        )
        return state

    def run_full_game(self, state: GameState | None = None) -> GameState:
        state = state or self.setup_game()
        self._hydrate_belief(state)
        while state.status != "finished" and state.day < state.config.max_days:
            self.run_night(state)
            if state.status == "finished":
                break
            self.run_day(state)
        if state.status != "finished":
            winner = Faction.WOLF if len(state.alive_wolves()) >= len(state.alive_good()) else Faction.GOOD
            self._finish_game(state, winner, "max_days_score")
        return state

    def step(self, state: GameState) -> GameState:
        self._hydrate_belief(state)
        if state.status == "created":
            state.status = "running"
        if state.phase == Phase.SETUP:
            self._start_night(state)
            return state
        if state.phase == Phase.GAME_END:
            return state
        if state.phase == Phase.WIN_CHECK:
            if self._day_has_resolved(state):
                self._start_night(state)
            else:
                self._start_day_announcement(state)
            return state
        if state.phase == Phase.NIGHT_START:
            self._set_phase(state, Phase.WEREWOLF_KILL)
            return state
        if state.phase == Phase.WEREWOLF_KILL:
            self._run_werewolf_kill_phase(state)
            self._set_phase(state, Phase.SEER_CHECK)
            return state
        if state.phase == Phase.SEER_CHECK:
            self._run_seer_check_phase(state)
            self._set_phase(state, Phase.WITCH_ACTION)
            return state
        if state.phase == Phase.WITCH_ACTION:
            self._run_witch_action_phase(state)
            self._set_phase(state, Phase.NIGHT_RESOLUTION)
            return state
        if state.phase == Phase.NIGHT_RESOLUTION:
            self._resolve_night_phase(state)
            return state
        if state.phase == Phase.DAY_ANNOUNCEMENT:
            self._begin_speech_phase(state)
            return state
        if state.phase == Phase.SPEECH:
            done = self._step_one_speech(state)
            if done:
                self._begin_vote_phase(state)
            return state
        if state.phase == Phase.VOTE:
            done = self._step_one_vote(state)
            if done:
                self._resolve_exile(state)
            return state
        if state.phase == Phase.EXILE_RESOLUTION:
            self._win_check(state)
            return state
        self.run_night(state)
        return state

    def _day_has_resolved(self, state: GameState) -> bool:
        return any(vote.get("day") == state.day for vote in state.public_votes) or any(
            speech.get("day") == state.day for speech in state.public_speeches
        )

    def _hydrate_belief(self, state: GameState) -> None:
        graph = SocialBeliefGraph()
        for player in state.players:
            graph.ensure_player(player.id, player.alive)
        for node in state.belief.get("nodes", []):
            parsed = BeliefNode.model_validate(node)
            graph.nodes[parsed.player_id] = parsed
        for edge in state.belief.get("edges", []):
            graph.edges.append(BeliefEdge.model_validate(edge))
        self.belief = graph

    def run_night(self, state: GameState) -> None:
        self._start_night(state)
        self._set_phase(state, Phase.WEREWOLF_KILL)
        self._run_werewolf_kill_phase(state)
        self._set_phase(state, Phase.SEER_CHECK)
        self._run_seer_check_phase(state)
        self._set_phase(state, Phase.WITCH_ACTION)
        self._run_witch_action_phase(state)
        self._set_phase(state, Phase.NIGHT_RESOLUTION)
        self._resolve_night_phase(state)

    def _start_night(self, state: GameState) -> None:
        state.day += 1
        state.rounds = state.day
        state.night_target = None
        state.saved_target = None
        state.poisoned_target = None
        state.announced_deaths = []
        state.speech_index = 0
        state.vote_index = 0
        self._set_phase(state, Phase.NIGHT_START)

    def _run_werewolf_kill_phase(self, state: GameState) -> None:
        target = self._wolf_night_discussion_until_consensus(state)
        state.night_target = target
        self._add_event(
            state,
            EventType.NIGHT_KILL_SELECTED,
            actor_id=None,
            target_id=target,
            payload={"target_id": target},
            public_payload={"night_action": "resolved_hidden"},
            private_payload={"wolf_target": target},
        )

    def _run_seer_check_phase(self, state: GameState) -> None:
        seer = self._alive_role(state, Role.SEER)
        if seer:
            trace, _ = self.agent_runner.decide(
                state,
                seer.id,
                ActionType.SEER_CHECK,
                self.belief,
                strategy=self._strategy_for(state, seer.id),
            )
            action = trace.parsed_action
            if action.action_type == ActionType.SEER_CHECK and action.target_player_id:
                target_player = state.get_player(action.target_player_id)
                result = "wolf" if target_player.faction == Faction.WOLF else "good"
                seer.skill_state.setdefault("checked", []).append(target_player.id)
                reason_text = action.public_reason or action.speech or ""
                private_reason = action.private_decision_summary or reason_text
                check = {
                    "day": state.day,
                    "seer_id": seer.id,
                    "target_id": target_player.id,
                    "result": result,
                    "public_reason": reason_text,
                    "private_reason": private_reason,
                }
                seer.private_results.append(check)
                state.seer_results.append(check)
                self._add_event(
                    state,
                    EventType.SEER_CHECKED,
                    actor_id=seer.id,
                    target_id=target_player.id,
                    payload=check,
                    public_payload={"night_action": "seer_check_hidden"},
                    private_payload=check,
                )

    def _run_witch_action_phase(self, state: GameState) -> None:
        witch = self._alive_role(state, Role.WITCH)
        if witch and state.night_target and witch.skill_state.get("antidote"):
            preferred = ActionType.WITCH_SAVE
        elif witch and state.day >= 2 and witch.skill_state.get("poison"):
            preferred = ActionType.WITCH_POISON
        else:
            preferred = ActionType.SKIP
        if witch:
            trace, _ = self.agent_runner.decide(
                state,
                witch.id,
                preferred,
                self.belief,
                strategy=self._strategy_for(state, witch.id),
            )
            action = trace.parsed_action
            if action.action_type == ActionType.WITCH_SAVE and action.target_player_id:
                state.saved_target = action.target_player_id
                witch.skill_state["antidote"] = False
                reason_text = action.public_reason or action.speech or ""
                private_reason = action.private_decision_summary or reason_text
                self._add_event(
                    state,
                    EventType.WITCH_USED_MEDICINE,
                    actor_id=witch.id,
                    target_id=action.target_player_id,
                    payload={
                        "medicine": "antidote",
                        "target_id": action.target_player_id,
                        "public_reason": reason_text,
                        "private_reason": private_reason,
                    },
                    public_payload={"night_action": "witch_action_hidden"},
                    private_payload={
                        "medicine": "antidote",
                        "target_id": action.target_player_id,
                        "public_reason": reason_text,
                        "private_reason": private_reason,
                    },
                )
            elif action.action_type == ActionType.WITCH_POISON and action.target_player_id:
                state.poisoned_target = action.target_player_id
                witch.skill_state["poison"] = False
                reason_text = action.public_reason or action.speech or ""
                private_reason = action.private_decision_summary or reason_text
                self._add_event(
                    state,
                    EventType.WITCH_USED_MEDICINE,
                    actor_id=witch.id,
                    target_id=action.target_player_id,
                    payload={
                        "medicine": "poison",
                        "target_id": action.target_player_id,
                        "public_reason": reason_text,
                        "private_reason": private_reason,
                    },
                    public_payload={"night_action": "witch_action_hidden"},
                    private_payload={
                        "medicine": "poison",
                        "target_id": action.target_player_id,
                        "public_reason": reason_text,
                        "private_reason": private_reason,
                    },
                )

    def _resolve_night_phase(self, state: GameState) -> None:
        deaths: list[tuple[int, str]] = []
        if state.night_target and state.night_target != state.saved_target:
            deaths.append((state.night_target, "night_kill"))
        if state.poisoned_target:
            deaths.append((state.poisoned_target, "poison"))
        for player_id, reason in dict(deaths).items():
            self._kill_player(state, player_id, reason)
        self._win_check(state)

    def run_day(self, state: GameState) -> None:
        if state.status == "finished":
            return
        self._start_day_announcement(state)
        self._begin_speech_phase(state)
        speech_order = self._speech_order(state)
        alive_ids = [p.id for p in speech_order]
        for player in speech_order:
            state.current_speaker = player.id
            trace, _ = self.agent_runner.decide(
                state,
                player.id,
                ActionType.SPEECH,
                self.belief,
                strategy=self._strategy_for(state, player.id),
            )
            action = trace.parsed_action
            speech = self._public_speech(
                action.speech or f"P{player.id}: 跳过发言。",
                state,
                player,
                ActionType.SPEECH,
            )
            item = {
                "day": state.day,
                "player_id": player.id,
                "speech": speech,
                "public_reason": self._public_reason(action.public_reason, player, ActionType.SPEECH),
            }
            state.public_speeches.append(item)
            self.belief.update_from_speech(player.id, speech, alive_ids)
            self._add_event(
                state,
                EventType.SPEECH_ADDED,
                actor_id=player.id,
                payload=item,
                public_payload=item,
            )
        state.current_speaker = None

        self._begin_vote_phase(state)
        votes: list[int] = []
        state.public_votes = [vote for vote in state.public_votes if vote.get("day") != state.day]
        for player in list(state.alive_players()):
            trace, _ = self.agent_runner.decide(
                state,
                player.id,
                ActionType.VOTE,
                self.belief,
                strategy=self._strategy_for(state, player.id),
            )
            action = trace.parsed_action
            target = action.vote_target or action.target_player_id
            player.vote_target = target
            if target:
                votes.append(target)
                self.belief.update_from_vote(player.id, target)
            item = {
                "day": state.day,
                "voter_id": player.id,
                "target_id": target,
                "public_reason": self._public_reason(action.public_reason, player, ActionType.VOTE, target),
            }
            state.public_votes.append(item)
            self._add_event(
                state,
                EventType.VOTE_CAST,
                actor_id=player.id,
                target_id=target,
                payload=item,
                public_payload=item,
            )

        self._resolve_exile(state)
        self._win_check(state)

    def _start_day_announcement(self, state: GameState) -> None:
        if state.status == "finished":
            return
        self._set_phase(state, Phase.DAY_ANNOUNCEMENT)
        self._add_event(
            state,
            EventType.DAY_ANNOUNCED,
            payload={"announced_deaths": list(state.announced_deaths)},
            public_payload={"announced_deaths": list(state.announced_deaths)},
        )
        self._trigger_announced_night_death_followups(state)

    def _trigger_announced_night_death_followups(self, state: GameState) -> None:
        for player_id in list(state.announced_deaths):
            player = state.get_player(player_id)
            if player.alive or player.death_reason not in {"night_kill", "poison"}:
                continue
            if not self._has_last_words_spoken(state, player_id):
                self._trigger_last_words(state, player_id)
            if self._can_hunter_trigger(state, player_id, player.death_reason):
                self._hunter_shot(state)

    def _has_last_words_spoken(self, state: GameState, player_id: int) -> bool:
        return any(
            event.event_type == EventType.LAST_WORDS_SPOKEN
            and event.actor_id == player_id
            and event.day == state.day
            for event in state.events
        )

    def _begin_speech_phase(self, state: GameState) -> None:
        if state.status == "finished":
            return
        self._set_phase(state, Phase.SPEECH)
        state.speech_index = 0

    def _step_one_speech(self, state: GameState) -> bool:
        """Execute one player's speech. Returns True if all speeches are done."""
        if state.status == "finished":
            return True
        speech_order = self._speech_order(state)
        if state.speech_index >= len(speech_order):
            state.current_speaker = None
            return True

        player = speech_order[state.speech_index]
        alive_ids = [p.id for p in speech_order]
        state.current_speaker = player.id

        trace, _ = self.agent_runner.decide(
            state,
            player.id,
            ActionType.SPEECH,
            self.belief,
            strategy=self._strategy_for(state, player.id),
        )
        action = trace.parsed_action
        speech = self._public_speech(
            action.speech or f"P{player.id}: 跳过发言。",
            state,
            player,
            ActionType.SPEECH,
        )
        item = {
            "day": state.day,
            "player_id": player.id,
            "speech": speech,
            "public_reason": self._public_reason(action.public_reason, player, ActionType.SPEECH),
        }
        state.public_speeches.append(item)
        self.belief.update_from_speech(player.id, speech, alive_ids)
        self._add_event(
            state,
            EventType.SPEECH_ADDED,
            actor_id=player.id,
            payload=item,
            public_payload=item,
        )

        state.speech_index += 1
        return state.speech_index >= len(speech_order)

    def _begin_vote_phase(self, state: GameState) -> None:
        if state.status == "finished":
            return
        state.current_speaker = None
        self._set_phase(state, Phase.VOTE)
        state.vote_index = 0
        state.public_votes = [vote for vote in state.public_votes if vote.get("day") != state.day]

    def _step_one_vote(self, state: GameState) -> bool:
        """Execute one player's vote. Returns True if all votes are done."""
        if state.status == "finished":
            return True
        alive = list(state.alive_players())
        if state.vote_index >= len(alive):
            return True

        player = alive[state.vote_index]
        trace, _ = self.agent_runner.decide(
            state,
            player.id,
            ActionType.VOTE,
            self.belief,
            strategy=self._strategy_for(state, player.id),
        )
        action = trace.parsed_action
        target = action.vote_target or action.target_player_id
        player.vote_target = target
        if target:
            self.belief.update_from_vote(player.id, target)
        reason_text = action.public_reason or action.speech or ""
        item = {
            "day": state.day,
            "voter_id": player.id,
            "target_id": target,
            "public_reason": self._public_reason(reason_text, player, ActionType.VOTE, target),
        }
        state.public_votes.append(item)
        self._add_event(
            state,
            EventType.VOTE_CAST,
            actor_id=player.id,
            target_id=target,
            payload=item,
            public_payload=item,
        )

        state.vote_index += 1
        return state.vote_index >= len(alive)

    def _resolve_exile(self, state: GameState) -> None:
        if state.status == "finished":
            return
        self._set_phase(state, Phase.EXILE_RESOLUTION)
        votes = [vote["target_id"] for vote in state.public_votes if vote.get("day") == state.day and vote.get("target_id")]
        exile = self._resolve_vote(votes)
        state.exile_target = exile
        if exile:
            self._kill_player(state, exile, "exile")
            self._add_event(
                state,
                EventType.PLAYER_EXILED,
                target_id=exile,
                payload={"target_id": exile},
                public_payload={"target_id": exile},
            )
            self._trigger_last_words(state, exile)
            if self._can_hunter_trigger(state, exile, "exile"):
                self._hunter_shot(state)

    def _speech_order(self, state: GameState) -> list[PlayerState]:
        alive = sorted(state.alive_players(), key=lambda player: player.id)
        if not alive:
            return []
        if state.announced_deaths:
            start_id = max(state.announced_deaths)
        else:
            start_id = self.rng.choice(alive).id
        start_index = next((index for index, player in enumerate(alive) if player.id >= start_id), 0)
        return alive[start_index:] + alive[:start_index]

    def _wolf_night_discussion_until_consensus(self, state: GameState) -> int | None:
        wolves = list(state.alive_wolves())
        if not wolves:
            return None
        self.rng.shuffle(wolves)
        initiator_id = wolves[0].id
        max_rounds = max(1, state.config.max_wolf_discussion_rounds)
        last_actions = []

        for round_index in range(1, max_rounds + 1):
            round_actions = []
            for wolf in wolves:
                trace, _ = self.agent_runner.decide(
                    state,
                    wolf.id,
                    ActionType.WEREWOLF_KILL,
                    self.belief,
                    strategy=self._strategy_for(state, wolf.id),
                )
                action = self._normalize_wolf_kill_action(state, trace.parsed_action)
                if action.action_type != ActionType.WEREWOLF_KILL:
                    continue
                round_actions.append(action)
                state.wolf_team_private_chat.append(
                    {
                        "day": state.day,
                        "round": round_index,
                        "wolf_id": wolf.id,
                        "speaker_role": "initiator" if wolf.id == initiator_id else "responder",
                        "speech": action.speech or action.private_decision_summary,
                        "target": action.target_player_id,
                    }
                )

            targets = [action.chosen_target() for action in round_actions if action.chosen_target()]
            last_actions = round_actions or last_actions
            if len(targets) == len(wolves) and targets and all(target == targets[0] for target in targets):
                state.wolf_team_private_chat.append(
                    {
                        "day": state.day,
                        "round": round_index,
                        "wolf_id": None,
                        "speaker_role": "consensus",
                        "speech": f"狼队第{round_index}轮达成一致：击杀 P{targets[0]}。",
                        "target": targets[0],
                    }
                )
                return targets[0]
            if targets:
                preferred_target = self._publish_wolf_discussion_state(state, round_index, targets)
                state.wolf_team_private_chat.append(
                    {
                        "day": state.day,
                        "round": round_index,
                        "wolf_id": None,
                        "speaker_role": "system",
                        "speech": f"本轮狼人意见未一致，下一轮优先向 P{preferred_target} 收敛。",
                        "target": preferred_target,
                    }
                )

        return self._resolve_wolf_discussion_fallback(last_actions)

    def _resolve_wolf_discussion_fallback(self, actions) -> int | None:
        targets = [action.chosen_target() for action in actions if action.chosen_target()]
        if not targets:
            return None
        counts = Counter(targets)
        top_count = counts.most_common(1)[0][1]
        leaders = [target for target, count in counts.items() if count == top_count]
        return int(sorted(leaders)[0])

    def _publish_wolf_discussion_state(self, state: GameState, round_index: int, targets: list[int]) -> int:
        counts = Counter(targets)
        preferred_target = int(sorted(
            [target for target, count in counts.items() if count == max(counts.values())]
        )[0])
        memory = dict(state.wolf_team_memory or {})
        previous_rounds = list(memory.get("night_discussion", {}).get("previous_rounds", []))
        previous_rounds.append({"round": round_index, "targets": list(targets)})
        memory["night_discussion"] = {
            "day": state.day,
            "round": round_index,
            "proposed_targets": list(targets),
            "preferred_target": preferred_target,
            "previous_rounds": previous_rounds[-state.config.max_wolf_discussion_rounds:],
            "instruction": f"上一轮未达成一致；下一轮优先收敛到 P{preferred_target}，除非该目标已经非法。",
        }
        state.wolf_team_memory = memory
        return preferred_target

    def _normalize_wolf_kill_action(self, state: GameState, action):
        target_from_speech = self._target_from_wolf_speech(action.speech or "")
        if target_from_speech is None or target_from_speech == action.chosen_target():
            return action
        valid_targets = {
            player.id
            for player in state.alive_players()
            if player.role != Role.WEREWOLF or state.config.allow_wolf_self_kill
        }
        if target_from_speech not in valid_targets:
            return action
        summary = action.private_decision_summary or ""
        if summary:
            summary += " "
        summary += f"Normalized night target from wolf chat speech to P{target_from_speech}."
        return action.model_copy(
            update={
                "target_player_id": target_from_speech,
                "private_decision_summary": summary,
            }
        )

    def _target_from_wolf_speech(self, speech: str) -> int | None:
        patterns = [
            r"(?:统一刀口|刀口|建议|选择|目标|处理|袭击|击杀|刀)\D{0,8}P?(\d+)\s*号?",
            r"P(\d+)\s*号?\D{0,6}(?:作为刀口|优先|最该处理|值得处理)",
        ]
        for pattern in patterns:
            match = re.search(pattern, speech)
            if match:
                return int(match.group(1))
        return None

    def _public_speech(
        self,
        speech: str,
        state: GameState,
        player: PlayerState,
        action_type: ActionType,
    ) -> str:
        safe, changed, _ = self.public_guard.sanitize_public_text(
            speech,
            actor_role=player.role,
            action_type=action_type,
            field="speech",
        )
        if changed:
            return safe
        return self._truncate_speech(safe, state)

    def _public_reason(
        self,
        reason: str | None,
        player: PlayerState,
        action_type: ActionType,
        target_id: int | None = None,
    ) -> str:
        safe, _, _ = self.public_guard.sanitize_public_text(
            reason,
            actor_role=player.role,
            action_type=action_type,
            target_id=target_id,
            field="public_reason",
        )
        return safe

    def _truncate_speech(self, speech: str, state: GameState) -> str:
        return compress_public_speech(speech, state.config.max_speech_chars)

    def _resolve_vote(self, votes: list[int]) -> int | None:
        if not votes:
            return None
        counts = Counter(votes)
        target, top_count = counts.most_common(1)[0]
        if list(counts.values()).count(top_count) > 1:
            return None
        return int(target)

    def _hunter_shot(self, state: GameState) -> None:
        hunter = next((p for p in state.players if p.role == Role.HUNTER), None)
        if not hunter or not hunter.skill_state.get("can_shoot") or hunter.skill_state.get("shot_used"):
            return
        self._set_phase(state, Phase.HUNTER_SHOT)
        trace, _ = self.agent_runner.decide(
            state,
            hunter.id,
            ActionType.HUNTER_SHOOT,
            self.belief,
            strategy=self._strategy_for(state, hunter.id),
        )
        action = trace.parsed_action
        target = action.target_player_id
        hunter.skill_state["shot_used"] = True
        hunter.skill_state["can_shoot"] = False
        if target:
            self._kill_player(state, target, "hunter_shot")
            self._trigger_last_words(state, target)
        self._add_event(
            state,
            EventType.HUNTER_SHOT,
            actor_id=hunter.id,
            target_id=target,
            payload={"target_id": target},
            public_payload={"hunter_id": hunter.id, "target_id": target},
        )

    def _can_hunter_trigger(self, state: GameState, player_id: int, reason: str) -> bool:
        player = state.get_player(player_id)
        if player.role != Role.HUNTER:
            return False
        if reason == "poison" and not state.config.hunter_can_shoot_when_poisoned:
            return False
        if player.skill_state.get("shot_used"):
            return False
        player.skill_state["can_shoot"] = True
        return True

    def _kill_player(self, state: GameState, player_id: int, reason: str) -> None:
        player = state.get_player(player_id)
        if not player.alive:
            return
        player.alive = False
        player.death_reason = reason
        if player_id not in state.announced_deaths:
            state.announced_deaths.append(player_id)
        self.belief.ensure_player(player_id, alive=False)
        self._add_event(
            state,
            EventType.PLAYER_DIED,
            target_id=player_id,
            payload={"target_id": player_id, "reason": reason, "role": player.role.value},
            public_payload={"target_id": player_id, "reason": reason},
            private_payload={"role": player.role.value, "faction": player.faction.value},
        )

    def _trigger_last_words(self, state: GameState, player_id: int) -> None:
        player = state.get_player(player_id)
        if player.alive:
            return
        previous_phase = state.phase
        self._set_phase(state, Phase.LAST_WORDS)
        trace, _ = self.agent_runner.decide(
            state,
            player_id,
            ActionType.LAST_WORDS,
            self.belief,
            strategy=self._strategy_for(state, player_id),
        )
        action = trace.parsed_action
        speech = self._public_speech(
            action.speech or f"P{player_id}: 无遗言。",
            state,
            player,
            ActionType.LAST_WORDS,
        )
        item = {
            "day": state.day,
            "player_id": player_id,
            "speech": speech,
            "public_reason": self._public_reason(action.public_reason, player, ActionType.LAST_WORDS),
        }
        self._add_event(
            state,
            EventType.LAST_WORDS_SPOKEN,
            actor_id=player_id,
            payload=item,
            public_payload=item,
        )
        self._set_phase(state, previous_phase)

    def _alive_role(self, state: GameState, role: Role) -> PlayerState | None:
        return next((player for player in state.players if player.alive and player.role == role), None)

    def _strategy_for(self, state: GameState, player_id: int) -> dict:
        player = state.get_player(player_id)
        version = player.strategy_version or state.config.strategy_version
        strategy = self.strategy_loader.load_role(player.role.value, version)
        if not strategy:
            strategy = self.strategy_loader.load_role(player.role.value)
        return strategy

    def _win_check(self, state: GameState) -> None:
        if state.status == "finished":
            return
        self._set_phase(state, Phase.WIN_CHECK)
        winner, reason = evaluate_winner(state)
        if winner:
            self._finish_game(state, winner, reason)

    def _finish_game(self, state: GameState, winner: Faction, reason: str) -> None:
        state.status = "finished"
        state.phase = Phase.GAME_END
        state.winner = winner
        state.winner_reason = reason
        state.belief = self.belief.as_public_dict()
        self._add_event(
            state,
            EventType.GAME_ENDED,
            payload={"winner": winner.value, "reason": reason},
            public_payload={"winner": winner.value, "reason": reason},
        )

    def _set_phase(self, state: GameState, phase: Phase) -> None:
        state.phase = phase
        state.belief = self.belief.as_public_dict()
        state.mark_updated()
        self._add_event(
            state,
            EventType.PHASE_CHANGED,
            payload={"phase": phase.value},
            public_payload={"phase": phase.value},
        )

    def _add_event(
        self,
        state: GameState,
        event_type: EventType,
        actor_id: int | None = None,
        target_id: int | None = None,
        payload: dict | None = None,
        public_payload: dict | None = None,
        private_payload: dict | None = None,
    ) -> None:
        state.events.append(
            GameEvent(
                game_id=state.game_id,
                day=state.day,
                phase=state.phase,
                event_type=event_type,
                actor_id=actor_id,
                target_id=target_id,
                payload=payload or {},
                public_payload=public_payload or {},
                private_payload=private_payload or {},
                created_at=datetime.now(UTC),
            )
        )
        state.mark_updated()


def create_demo_game(seed: int = 20260522, use_llm: bool = False) -> GameState:
    engine = WerewolfEngine(GameConfig(seed=seed, use_llm=use_llm))
    return engine.run_full_game()
