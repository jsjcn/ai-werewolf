from __future__ import annotations

import re

from app.game.actions import ActionType
from app.game.roles import Role

PRIVATE_LEAK_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        # Wolf team related
        r"狼队",
        r"狼人队友",
        r"我的队友",
        r"队友是",
        r"共享.*计划",
        r"白天协调票型",
        r"协调票型",
        r"归票条件",
        r"巩固狼队",
        r"保持好人伪装",
        r"倒钩",
        r"冲锋狼",
        r"卖队友",
        r"bus(?:sing)?",
        r"wolf[\s_-]*team",
        r"team[\s_-]*plan",
        r"teammate",
        # Private information
        r"private[_\s-]*(?:payload|decision|summary)",
        r"隐藏身份表",
        r"完整隐藏身份",
        r"夜间.*(?:击杀|刀|目标|行动)",
        r"昨晚.*(?:刀|杀|击杀).*P\d+",
        # Witch related
        r"女巫.*(?:解药|毒药).*(?:未公布|私密)",
        r"未公布.*(?:刀口|夜间)",
        r"我(?:救|毒)了",
        r"(?:解药|毒药).*(?:已用|未用)",
        r"我知道.*(?:刀口|被刀)",
        # Seer related
        r"我查验.*(?:未公开|私下)",
        r"未公开.*查验",
        r"私下.*(?:查验|验人)",
        r"我验出.*(?:未说|没说)",
        # Wolf night discussion
        r"我们.*(?:商量|讨论|决定).*刀",
        r"狼队.*(?:商量|讨论|决定)",
        r"夜里.*(?:我们|队友)",
        r"队友.*(?:说|建议|提议)",
        # Team coordination
        r"team_memory",
        r"wolf_team_memory",
        r"private_memory",
        r"role_specific",
        r"teammate_ids",
        r"wolf_ids",
        r"preferred_kill_target",
        r"daytime_vote_plan",
        r"fake_claim_plan",
        r"bussing_allowed",
        # Identity leaks
        r"我是狼人",
        r"我的真实身份",
        r"实际上我是",
        r"其实我是.*(?:狼|预言家|女巫|猎人)",
    )
)


class PublicSafetyGuard:
    """Last-mile guard for text that is about to become public game state."""

    def sanitize_public_text(
        self,
        text: str | None,
        *,
        actor_role: Role | str | None,
        action_type: ActionType | str,
        target_id: int | None = None,
        field: str = "speech",
    ) -> tuple[str, bool, list[str]]:
        normalized = (text or "").strip()
        if not normalized:
            return self._fallback(action_type, target_id, field), True, ["empty_public_text"]
        matches = [pattern.pattern for pattern in PRIVATE_LEAK_PATTERNS if pattern.search(normalized)]
        if not matches:
            return normalized, False, []
        return self._fallback(action_type, target_id, field), True, matches

    def _fallback(self, action_type: ActionType | str, target_id: int | None, field: str) -> str:
        action_value = action_type.value if isinstance(action_type, ActionType) else str(action_type)
        if field == "public_reason":
            if action_value == ActionType.VOTE.value and target_id is not None:
                return f"基于公开发言和票型，投给 P{target_id}。"
            if action_value == ActionType.SPEECH.value:
                return "基于公开发言和票型给出当前判断。"
            if action_value == ActionType.LAST_WORDS.value:
                return "基于公开信息留下遗言。"
            return "基于当前可公开信息做出的行动。"
        if action_value == ActionType.VOTE.value and target_id is not None:
            return f"我根据公开发言和票型，选择投给 P{target_id}。"
        if action_value == ActionType.LAST_WORDS.value:
            return "我的遗言只基于公开信息：请继续复盘发言、票型和站边，不要被含糊解释带偏。"
        return "我只基于公开信息发言：重点看发言前后是否一致、投票是否有理由，以及谁在回避明确站边。"


def compress_public_speech(text: str, limit: int) -> str:
    """Shrink speech to the configured limit without cutting a sentence mid-thought."""

    normalized = " ".join((text or "").split())
    if len(normalized) <= limit:
        return normalized
    if limit <= 20:
        return normalized[:limit]

    sentences = [
        part.strip()
        for part in re.split(r"(?<=[。！？!?；;])", normalized)
        if part.strip()
    ]
    kept: list[str] = []
    for sentence in sentences:
        candidate = "".join(kept) + sentence
        if len(candidate) <= limit:
            kept.append(sentence)
            continue
        break
    compressed = "".join(kept).strip()
    if len(compressed) >= max(20, int(limit * 0.55)):
        return compressed

    first = sentences[0] if sentences else normalized
    summary = _summarize_overlong_sentence(first, limit)
    if len(summary) <= limit:
        return summary
    return summary[: max(0, limit - 1)].rstrip("，,；;、 ") + "。"


def _summarize_overlong_sentence(sentence: str, limit: int) -> str:
    useful_clauses = [
        clause.strip()
        for clause in re.split(r"[，,；;、]", sentence)
        if clause.strip()
    ]
    if not useful_clauses:
        return sentence
    prefix = useful_clauses[0]
    if len(prefix) > limit - 12:
        prefix = prefix[: max(8, limit - 12)].rstrip()
    if any("P" in clause for clause in useful_clauses[1:]):
        for clause in useful_clauses[1:]:
            candidate = f"{prefix}，{clause}。"
            if "P" in clause and len(candidate) <= limit:
                return candidate
    return f"{prefix}。"
