from __future__ import annotations

import random

from app.belief.graph import SocialBeliefGraph
from app.belief.scorer import most_suspicious_alive
from app.game.actions import ActionType, AgentAction
from app.game.context_projector import Observation
from app.game.public_safety import compress_public_speech


def _alive_ids(obs: Observation) -> list[int]:
    return [player.id for player in obs.public.alive_players]


def _first_candidate(candidates: list[int], self_id: int) -> int | None:
    for candidate in candidates:
        if candidate != self_id:
            return candidate
    return None


def _as_int(value: object) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _preferred_wolf_discussion_target(obs: Observation, strategy: dict) -> int | None:
    discussion = strategy.get("wolf_night_discussion") or obs.role_extras.wolf_team_memory.get("night_discussion") or {}
    target = _as_int(discussion.get("preferred_target"))
    if target is None:
        return None
    candidates = set(obs.role_extras.night_kill_candidates)
    return target if target in candidates else None


def _roleplay(strategy: dict) -> dict:
    value = strategy.get("roleplay", {})
    return value if isinstance(value, dict) else {}


def _virtual_player(strategy: dict) -> dict:
    player = _roleplay(strategy).get("virtual_player", {})
    return player if isinstance(player, dict) else {}


def _private_mind(strategy: dict) -> dict:
    mind = _roleplay(strategy).get("private_mind", {})
    return mind if isinstance(mind, dict) else {}


def _speech_cfg_list(strategy: dict, key: str) -> list[str]:
    value = strategy.get("speech", {}).get(key)
    if not isinstance(value, list):
        value = _virtual_player(strategy).get(key)
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if item]


def _persona_name(strategy: dict, self_id: int) -> str:
    persona = _virtual_player(strategy)
    name = str(persona.get("name") or strategy.get("speech", {}).get("persona_name") or f"P{self_id}")
    nickname = str(persona.get("nickname") or strategy.get("speech", {}).get("persona_nickname") or "")
    if nickname:
        return f"P{self_id}（{name}·{nickname}）"
    return f"P{self_id}（{name}）"


def _first_text(values: list[str], fallback: str = "") -> str:
    return values[0] if values else fallback


def _persona_logic(strategy: dict) -> str:
    style = strategy.get("style", {})
    persona = _virtual_player(strategy)
    return str(style.get("persona_logic_style") or persona.get("logic_style") or "公开信息推理")


def _persona_phrase(strategy: dict, index: int = 0) -> str:
    phrases = _speech_cfg_list(strategy, "signature_phrases")
    if not phrases:
        return ""
    return phrases[index % len(phrases)]


def _persona_habit(strategy: dict) -> str:
    return _first_text(_speech_cfg_list(strategy, "table_habits"), "我会按公开信息留下判断。")


def _memory_bias(strategy: dict) -> str:
    memory = strategy.get("memory", {})
    if isinstance(memory, dict) and memory.get("memory_style"):
        return str(memory["memory_style"])
    mind = _private_mind(strategy)
    return str(mind.get("memory_style") or "记录发言和投票变化")


def _fit_speech(text: str, strategy: dict) -> str:
    formatted = strategy.get("formatted_discussion_input", {})
    constraints = formatted.get("constraints", {}) if isinstance(formatted, dict) else {}
    max_chars = constraints.get("max_speech_chars", 240) if isinstance(constraints, dict) else 240
    try:
        limit = max(80, int(max_chars))
    except (TypeError, ValueError):
        limit = 240
    return compress_public_speech(text, limit)


class HeuristicRoleAgent:
    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random(20260522)

    def decide(
        self,
        observation: Observation,
        preferred_action: ActionType,
        belief: SocialBeliefGraph,
        strategy: dict | None = None,
    ) -> AgentAction:
        strategy = strategy or {}
        role = observation.private.self_role
        if preferred_action == ActionType.SPEECH:
            return self._speech(observation, belief, strategy)
        if preferred_action == ActionType.VOTE:
            return self._vote(observation, belief, strategy)
        if preferred_action == ActionType.LAST_WORDS:
            return self._last_words(observation, belief, strategy)
        if role == "werewolf" and preferred_action == ActionType.WEREWOLF_KILL:
            return self._wolf_kill(observation, belief, strategy)
        if role == "seer" and preferred_action == ActionType.SEER_CHECK:
            return self._seer_check(observation, belief, strategy)
        if role == "witch" and preferred_action in {ActionType.WITCH_SAVE, ActionType.WITCH_POISON}:
            return self._witch_action(observation, preferred_action, belief, strategy)
        if role == "hunter" and preferred_action == ActionType.HUNTER_SHOOT:
            return self._hunter_shoot(observation, belief, strategy)
        return self.skip("No legal role-specific action available.")

    def fallback(
        self,
        observation: Observation,
        preferred_action: ActionType,
        belief: SocialBeliefGraph,
        reason: str,
        strategy: dict | None = None,
    ) -> AgentAction:
        action = self.decide(observation, preferred_action, belief, strategy)
        action.private_decision_summary = f"Fallback after invalid action: {reason}"
        return action

    def skip(self, reason: str) -> AgentAction:
        return AgentAction(
            action_type=ActionType.SKIP,
            confidence=0.2,
            public_reason="跳过",
            private_decision_summary=reason,
        )

    def _speech(self, obs: Observation, belief: SocialBeliefGraph, strategy: dict) -> AgentAction:
        self_id = obs.private.self_player_id
        alive = _alive_ids(obs)
        suspect = most_suspicious_alive(belief, alive, exclude={self_id}) or _first_candidate(alive, self_id)
        role = obs.private.self_role
        speech_cfg = strategy.get("speech", {})
        style_cfg = strategy.get("style", {})
        accuse_strength = float(speech_cfg.get("accuse_strength", style_cfg.get("aggression", 0.5)))
        claim_frequency = float(speech_cfg.get("claim_frequency", 0.0))
        speaker = _persona_name(strategy, self_id)
        phrase = _persona_phrase(strategy)
        logic = _persona_logic(strategy)
        habit = _persona_habit(strategy)
        memory_bias = _memory_bias(strategy)

        # Check if there are any public speeches or votes to reference
        has_speeches = len(obs.public.public_speeches) > 0
        has_votes = len(obs.public.public_votes) > 0

        if role == "werewolf":
            bluff = float(style_cfg.get("bluffing", 0.5))
            # Use context-appropriate template based on available information
            if has_speeches or has_votes:
                # There is history to reference
                speech = (
                    f"{speaker}: {phrase}。我先按{logic}拆一下，P{suspect} 的票型和发言节奏不在一条线上。"
                    f"{habit} 这一轮我不会把话说满，但会先把 P{suspect} 放进第一狼坑。"
                )
            else:
                # First speech of the day - no history to reference
                speech = (
                    f"{speaker}: {phrase}。我先按{logic}分析一下场上局势，"
                    f"从座位和身份推测来看，P{suspect} 的位置需要重点关注。{habit} "
                    f"这一轮我不会把话说满，但会先把 P{suspect} 放进观察名单。"
                )
            if bluff > 0.65 and claim_frequency > 0.2:
                speech += " 如果有人跳信息位，我会看他的验人链和投票链能不能互相咬合，不吃单边归票。"
        elif role == "seer":
            latest = obs.role_extras.latest_check_result
            if latest and claim_frequency >= 0.4:
                result = "狼人" if latest["result"] == "wolf" else "好人"
                speech = (
                    f"{speaker}: {phrase}。我摊牌给硬信息，P{latest['target_id']} 是{result}。"
                    f"这不是直觉，是我的查验结果；接下来请围绕这个结果回看 P{suspect} 的站边。"
                )
            else:
                if has_speeches:
                    speech = (
                        f"{speaker}: {phrase}。我先不急着把底牌掀开，按{logic}看，"
                        f"P{suspect} 的逻辑链需要重点审，尤其是他对前置发言的处理方式。"
                    )
                else:
                    speech = (
                        f"{speaker}: {phrase}。我先不急着把底牌掀开，按{logic}看，"
                        f"P{suspect} 的位置需要重点关注，等后续发言再做判断。"
                    )
        elif role == "witch":
            if has_votes or has_speeches:
                speech = (
                    f"{speaker}: {phrase}。我更关注轮次压力和今天的票型，"
                    f"P{suspect} 需要解释站边原因。{habit} 别把夜晚想象说成确定信息。"
                )
            else:
                speech = (
                    f"{speaker}: {phrase}。我更关注场上的发言逻辑，"
                    f"P{suspect} 的位置需要重点观察。{habit} 别把推测说成确定信息。"
                )
        elif role == "hunter":
            speech = (
                f"{speaker}: {phrase}。如果有人强推我，我会给出很清楚的视角。"
                f"现在按{logic}，我更怀疑 P{suspect}，他需要正面回应。"
            )
        else:
            if has_speeches or has_votes:
                speech = (
                    f"{speaker}: {phrase}。我是按公开信息打，{memory_bias}。"
                    f"目前 P{suspect} 的狼面最高，因为他的发言和投票没有形成稳定链条。"
                )
            else:
                speech = (
                    f"{speaker}: {phrase}。我是按{logic}分析，{memory_bias}。"
                    f"目前从位置和局势来看，P{suspect} 需要重点关注。"
                )
        speech = _fit_speech(speech, strategy)
        return AgentAction(
            action_type=ActionType.SPEECH,
            speech=speech,
            confidence=max(0.35, min(0.92, 0.45 + accuse_strength / 2)),
            public_reason="公开发言给出票型和怀疑对象",
            private_decision_summary=(
                f"{role} speech by {_virtual_player(strategy).get('name', f'P{self_id}')} "
                f"using {_persona_logic(strategy)}; target P{suspect}"
            ),
            evidence_refs=["public_speeches", "public_votes"],
            risk_assessment="moderate",
            expected_team_benefit="improves vote coordination",
        )

    def _vote(self, obs: Observation, belief: SocialBeliefGraph, strategy: dict) -> AgentAction:
        self_id = obs.private.self_player_id
        alive = _alive_ids(obs)
        exclude = {self_id}
        target = None
        if obs.private.self_role == "werewolf":
            target = self._wolf_vote_target(obs, strategy)
            if target is None:
                exclude.update(obs.role_extras.wolf_teammates)
        if target is None:
            target = most_suspicious_alive(belief, alive, exclude=exclude) or _first_candidate(alive, self_id)
        threshold = float(strategy.get("style", {}).get("suspicion_threshold", 0.5))
        private_summary = "Vote selected by suspicion graph and role constraints."
        if obs.private.self_role == "werewolf" and strategy.get("wolf_vote_plan"):
            private_summary = "Werewolf vote follows shared wolf vote plan unless bus conditions are authorized."
        phrase = _persona_phrase(strategy, 1)
        reason_prefix = f"{phrase}，" if phrase else ""
        return AgentAction(
            action_type=ActionType.VOTE,
            target_player_id=target,
            vote_target=target,
            confidence=max(0.35, min(0.9, 0.45 + threshold / 2)),
            public_reason=f"{reason_prefix}我投给 P{target}：按{_persona_logic(strategy)}看，他的公开行为最可疑。",
            private_decision_summary=private_summary,
            evidence_refs=["belief_graph", "public_votes"],
            risk_assessment="tie risk if votes split",
            expected_team_benefit="集中票型",
        )

    def _wolf_vote_target(self, obs: Observation, strategy: dict) -> int | None:
        plan = strategy.get("wolf_vote_plan") or obs.role_extras.wolf_vote_plan or {}
        alive = set(_alive_ids(obs))
        teammates = set(obs.role_extras.wolf_teammates)
        self_id = obs.private.self_player_id

        bus_target = _as_int(plan.get("bus_target"))
        if plan.get("bus_allowed") and bus_target in teammates and bus_target in alive:
            return bus_target

        for key in ("primary_target", "backup_target"):
            target = _as_int(plan.get(key))
            if target is None or target == self_id or target not in alive:
                continue
            if target in teammates:
                continue
            return target
        return None

    def _wolf_kill(self, obs: Observation, belief: SocialBeliefGraph, strategy: dict) -> AgentAction:
        candidates = obs.role_extras.night_kill_candidates
        target = _preferred_wolf_discussion_target(obs, strategy)
        if target is None:
            target = most_suspicious_alive(belief, candidates, exclude=set(obs.role_extras.wolf_teammates))
        if target is None:
            target = _first_candidate(candidates, obs.private.self_player_id)
        seer_hunting = float(strategy.get("style", {}).get("seer_hunting", 0.7))
        speech = (
            f"{_persona_name(strategy, obs.private.self_player_id)}: 我建议今晚先处理 P{target}。"
            f"从狼队视角看，他的影响力和身份弹性都值得优先削弱；"
            "如果队友有更明确的神职判断，可以继续压到同一刀口。"
        )
        return AgentAction(
            action_type=ActionType.WEREWOLF_KILL,
            target_player_id=target,
            speech=speech,
            confidence=max(0.45, min(0.95, 0.5 + seer_hunting / 2)),
            public_reason="",
            private_decision_summary=(
                f"{_virtual_player(strategy).get('name', 'wolf agent')} chooses P{target}; "
                f"wolf style: {_private_mind(strategy).get('wolf_style', 'reduce good-team coordination')}."
            ),
            evidence_refs=["wolf_team_memory", "belief_graph"],
            risk_assessment="avoid obvious kill when possible",
            expected_team_benefit="reduces good-team coordination",
        )

    def _seer_check(self, obs: Observation, belief: SocialBeliefGraph, strategy: dict) -> AgentAction:
        checked = {item["target_id"] for item in obs.role_extras.own_check_history}
        alive = _alive_ids(obs)
        target = most_suspicious_alive(belief, alive, exclude=checked | {obs.private.self_player_id})
        if target is None:
            target = _first_candidate([pid for pid in alive if pid not in checked], obs.private.self_player_id)
        threshold = float(strategy.get("style", {}).get("suspicion_threshold", 0.45))
        return AgentAction(
            action_type=ActionType.SEER_CHECK,
            target_player_id=target,
            confidence=max(0.45, min(0.92, 0.52 + threshold / 2)),
            private_decision_summary=(
                f"Check P{target} through {_persona_logic(strategy)}; unresolved suspicion is high."
            ),
            public_reason="",
            evidence_refs=["belief_graph", "public_speeches"],
            risk_assessment="may reveal information later",
            expected_team_benefit="adds verifiable alignment information",
        )

    def _witch_action(
        self,
        obs: Observation,
        preferred_action: ActionType,
        belief: SocialBeliefGraph,
        strategy: dict,
    ) -> AgentAction:
        victim = obs.role_extras.current_night_victim
        save_first_night = bool(strategy.get("night", {}).get("save_first_night", True))
        if (
            preferred_action == ActionType.WITCH_SAVE
            and victim
            and obs.role_extras.antidote_available
            and (save_first_night or obs.public.day > 1)
        ):
            return AgentAction(
                action_type=ActionType.WITCH_SAVE,
                target_player_id=victim,
                confidence=0.72,
                private_decision_summary=(
                    f"Use antidote on P{victim}; {_private_mind(strategy).get('power_role_style', 'preserve tempo')}."
                ),
                public_reason="",
                evidence_refs=["night_victim"],
                risk_assessment="may save a wolf if self-kill is enabled",
                expected_team_benefit="prevents night loss",
            )
        alive = _alive_ids(obs)
        target = most_suspicious_alive(belief, alive, exclude={obs.private.self_player_id})
        threshold = float(strategy.get("style", {}).get("suspicion_threshold", 0.68))
        target_node = belief.ensure_player(target) if target is not None else None
        if preferred_action == ActionType.WITCH_POISON and target and obs.role_extras.poison_available:
            if target_node and target_node.suspicion_score < threshold:
                return self.skip("Witch conserves poison until suspicion threshold is met.")
            return AgentAction(
                action_type=ActionType.WITCH_POISON,
                target_player_id=target,
                confidence=0.45,
                private_decision_summary=(
                    f"Poison P{target} based on accumulated suspicion and {_persona_logic(strategy)}."
                ),
                public_reason="",
                evidence_refs=["belief_graph"],
                risk_assessment="poison is scarce; avoid unless suspicion is strong",
                expected_team_benefit="can remove a likely wolf",
            )
        return self.skip("Witch conserves medicine.")

    def _hunter_shoot(self, obs: Observation, belief: SocialBeliefGraph, strategy: dict) -> AgentAction:
        alive = _alive_ids(obs)
        target = most_suspicious_alive(belief, alive, exclude={obs.private.self_player_id})
        if target is None:
            target = _first_candidate(alive, obs.private.self_player_id)
        threshold = float(strategy.get("style", {}).get("suspicion_threshold", 0.58))
        return AgentAction(
            action_type=ActionType.HUNTER_SHOOT,
            target_player_id=target,
            confidence=max(0.42, min(0.9, 0.45 + threshold / 2)),
            public_reason=f"{_persona_phrase(strategy, 1)}，猎人带走 P{target}",
            private_decision_summary=(
                f"Hunter shot P{target}; {_private_mind(strategy).get('power_role_style', 'highest suspicion target')}."
            ),
            evidence_refs=["belief_graph"],
            risk_assessment="single-use shot",
            expected_team_benefit="high upside if target is wolf",
        )

    def _last_words(self, obs: Observation, belief: SocialBeliefGraph, strategy: dict) -> AgentAction:
        self_id = obs.private.self_player_id
        role = obs.private.self_role
        alive = _alive_ids(obs)
        suspect = most_suspicious_alive(belief, alive, exclude={self_id}) or _first_candidate(alive, self_id)
        speaker = _persona_name(strategy, self_id)
        phrase = _persona_phrase(strategy, 2)

        if role == "seer":
            checks = obs.role_extras.own_check_history
            if checks:
                wolves = [c["target_id"] for c in checks if c.get("result") == "wolf"]
                goods = [c["target_id"] for c in checks if c.get("result") == "good"]
                speech = f"{speaker}: {phrase}。我是预言家，遗言公开查验结果："
                if wolves:
                    speech += f" P{',P'.join(map(str, wolves))} 是狼人。"
                if goods:
                    speech += f" P{',P'.join(map(str, goods))} 是好人。"
                speech += " 请好人阵营根据这些信息归票。"
            else:
                speech = f"{speaker}: {phrase}。我是预言家，但还没来得及查验。请好人继续推理。"
        elif role == "witch":
            speech = f"{speaker}: {phrase}。我是女巫，药已用/未用请自行推断。我认为 P{suspect} 最可疑，建议重点关注。"
        elif role == "hunter":
            speech = f"{speaker}: {phrase}。我是猎人，如果我被刀/毒可以开枪。当前最怀疑 P{suspect}。"
        elif role == "werewolf":
            speech = f"{speaker}: {phrase}。我站好人视角，P{suspect} 的逻辑链有问题。希望好人能看清局势。"
        else:
            speech = f"{speaker}: {phrase}。我是平民，根据公开信息判断 P{suspect} 最可疑。请好人阵营继续推进。"

        return AgentAction(
            action_type=ActionType.LAST_WORDS,
            speech=_fit_speech(speech, strategy),
            confidence=0.8,
            public_reason="遗言",
            private_decision_summary=(
                f"{role} last words by {_virtual_player(strategy).get('name', f'P{self_id}')} before elimination"
            ),
            evidence_refs=["own_check_history", "belief_graph"],
            risk_assessment="final statement",
            expected_team_benefit="provides information to team",
        )
