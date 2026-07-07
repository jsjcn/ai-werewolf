from __future__ import annotations

import json
from pathlib import Path

from app.game.actions import AgentAction
from app.game.context_projector import Observation

from .contracts import AgentInputEnvelope

PROMPT_ROOT = Path(__file__).resolve().parents[3] / "prompts"


class PromptBuilder:
    def load_role_prompt(self, role: str) -> str:
        path = PROMPT_ROOT / f"{role}.md"
        if path.exists():
            return path.read_text(encoding="utf-8")
        return f"You are the {role} agent. Output valid JSON only."

    def build_messages(
        self,
        observation: Observation,
        preferred_action: str,
        strategy: dict | None = None,
        input_contract: AgentInputEnvelope | None = None,
    ) -> list[dict]:
        role = observation.private.self_role
        strategy = strategy or {}
        roleplay = strategy.get("roleplay", {})
        system_prompt = self._with_roleplay_prompt(self.load_role_prompt(role), roleplay)
        payload = {
            "preferred_action": preferred_action,
            "strategy": strategy,
            "roleplay_contract": {
                "mode": "two_layer_roleplay_agent",
                "layer_1_virtual_player": roleplay.get("virtual_player", {}),
                "layer_1_private_mind": roleplay.get("private_mind", {}),
                "layer_2_assigned_game_role": roleplay.get("assigned_game_role", {"role": role}),
                "directive": roleplay.get(
                    "roleplay_directive",
                    "先保持虚拟玩家的人格连续性，再执行当前身份目标。",
                ),
            },
            "formatted_discussion_input": strategy.get("formatted_discussion_input", {}),
            "observation": observation.model_dump(mode="json"),
            "agent_input_contract": input_contract.llm_payload() if input_contract else None,
            "language": "zh-CN",
            "output_contract": {
                "action_type": "speech|vote|werewolf_kill|seer_check|witch_save|witch_poison|hunter_shoot|last_words|skip",
                "target_player_id": "integer or null",
                "speech": "中文公开发言，或者 null",
                "vote_target": "integer or null",
                "confidence": "0..1",
                "public_reason": "中文公开理由，简短，不泄露隐藏身份",
                "private_decision_summary": "中文审计摘要，不输出隐藏推理链",
                "risk_assessment": "中文风险评估",
                "expected_team_benefit": "中文阵营收益",
            },
            "hard_requirements": [
                "所有可读文本字段必须使用中文。",
                "必须先扮演 roleplay_contract.layer_1_virtual_player，再执行 layer_2_assigned_game_role 的身份目标。",
                "公开发言要体现虚拟玩家的语气、观察习惯和稳定人格，但不能为了人设破坏游戏规则。",
                "不得逐字公开 layer_1_private_mind；它只用于决定注意力、风险偏好和表达方式。",
                "public_reason 和公开 speech 只能使用公开发言、公开投票、公开死亡公告；不得写狼队计划、队友、夜间刀口、私有总结或系统私密字段。",
                "private_decision_summary 可以记录审计信息，但它绝不能被当作公开理由。",
                "如果 strategy.wolf_night_discussion 存在 preferred_target，狼人夜间行动必须优先向该目标收敛，除非目标已非法。",
                "不得输出完整隐藏身份表或未经允许的私密信息。",
                "只输出一个 JSON object，不要 Markdown。",
            ],
        }
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False, default=str)},
        ]

    def build_public_messages(
        self,
        observation: Observation,
        preferred_action: str,
        public_strategy: dict,
        approved_action: AgentAction,
        input_contract: AgentInputEnvelope | None = None,
    ) -> list[dict]:
        payload = {
            "preferred_action": preferred_action,
            "public_strategy": public_strategy,
            "public_observation": observation.public.model_dump(mode="json"),
            "agent_input_contract": input_contract.llm_payload() if input_contract else None,
            "approved_public_action": {
                "action_type": approved_action.action_type.value,
                "target_player_id": approved_action.target_player_id,
                "vote_target": approved_action.vote_target,
                "confidence": approved_action.confidence,
            },
            "language": "zh-CN",
            "output_contract": {
                "action_type": approved_action.action_type.value,
                "target_player_id": "must equal approved_public_action.target_player_id",
                "speech": "中文公开发言，或 null",
                "vote_target": "must equal approved_public_action.vote_target",
                "confidence": "0..1",
                "public_reason": "中文公开理由，只能引用 public_observation",
                "private_decision_summary": "写成空字符串；公开通道没有私有推理",
                "risk_assessment": "中文公开风险概括",
                "expected_team_benefit": "中文公开收益概括",
            },
            "hard_requirements": [
                "你是公开表达通道，只能读取 public_observation、public_strategy 和 approved_public_action。",
                "不得使用或猜测隐藏身份、队友、狼队计划、夜间行动、私有记忆、私有策略。",
                "不得改变 approved_public_action 中已经批准的目标。",
                "如果公开信息不足，就用票型、发言前后矛盾、站边、是否回避问题来解释。",
                "只输出一个 JSON object，不要 Markdown。",
            ],
        }
        return [
            {
                "role": "system",
                "content": (
                    "你是狼人杀的公开发言/公开理由生成器。"
                    "这是一个强隔离通道：你没有任何隐藏身份、队友或私有计划。"
                    "你只能把已经批准的公开动作表达成自然中文。"
                ),
            },
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False, default=str)},
        ]

    def summarize(self, observation: Observation, preferred_action: str) -> str:
        return (
            f"role={observation.private.self_role}; phase={observation.public.phase}; "
            f"preferred={preferred_action}; day={observation.public.day}"
        )

    def _with_roleplay_prompt(self, base_prompt: str, roleplay: dict) -> str:
        roleplay_prompt = roleplay.get("system_prompt")
        if not roleplay_prompt:
            return base_prompt
        return f"{base_prompt.rstrip()}\n{roleplay_prompt}"
