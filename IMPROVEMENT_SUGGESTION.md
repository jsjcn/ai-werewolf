"""
改进建议：为SchemaValidator添加智能JSON提取

当前代码：
    def parse(self, raw: str) -> tuple[AgentAction | None, str]:
        try:
            data = json.loads(raw)  # 直接解析，失败就放弃
        except json.JSONDecodeError as exc:
            return None, f"json_decode_error: {exc}"
        ...

改进后：
    def parse(self, raw: str) -> tuple[AgentAction | None, str]:
        # 尝试多种策略提取JSON
        data = self._extract_json(raw)
        if data is None:
            return None, "无法提取有效的JSON"
        ...
"""

# 建议的改进代码
import json
import re
from typing import Optional

class ImprovedSchemaValidator:
    def parse(self, raw: str) -> tuple[AgentAction | None, str]:
        """改进的解析方法，支持智能JSON提取"""
        # 策略1：直接解析
        data = self._try_direct_parse(raw)
        
        # 策略2：提取JSON对象
        if data is None:
            data = self._try_extract_json(raw)
        
        # 策略3：修复常见错误
        if data is None:
            data = self._try_fix_and_parse(raw)
        
        if data is None:
            return None, "无法从输出中提取有效的JSON"
        
        # Schema验证
        try:
            return AgentAction.model_validate(data), ""
        except ValidationError as exc:
            return None, f"schema_validation_error: {exc}"
    
    def _try_direct_parse(self, text: str) -> Optional[dict]:
        """尝试直接解析"""
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None
    
    def _try_extract_json(self, text: str) -> Optional[dict]:
        """尝试提取JSON对象"""
        # 提取代码块
        match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        
        # 提取第一个完整的JSON对象
        start = text.find('{')
        if start == -1:
            return None
        
        stack = 0
        in_string = False
        escape = False
        
        for i in range(start, len(text)):
            char = text[i]
            if escape:
                escape = False
                continue
            if char == '\\':
                escape = True
                continue
            if char == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if char == '{':
                stack += 1
            elif char == '}':
                stack -= 1
                if stack == 0:
                    try:
                        return json.loads(text[start:i+1])
                    except json.JSONDecodeError:
                        return None
        return None
    
    def _try_fix_and_parse(self, text: str) -> Optional[dict]:
        """尝试修复常见错误后解析"""
        # 移除注释
        text = re.sub(r'//.*?$', '', text, flags=re.MULTILINE)
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)
        
        # 移除尾部逗号
        text = re.sub(r',(\s*[}\]])', r'\1', text)
        
        # 补全括号
        open_braces = text.count('{')
        close_braces = text.count('}')
        if open_braces > close_braces:
            text += '}' * (open_braces - close_braces)
        
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None


# 预期效果：
# 
# 改进前：
#   LLM输出: "好的，我的决策是 {\"action_type\": \"vote\", \"target_id\": 3}"
#   结果: ❌ JSONDecodeError
#   使用: Fallback模板
#
# 改进后：
#   LLM输出: "好的，我的决策是 {\"action_type\": \"vote\", \"target_id\": 3}"
#   结果: ✅ 成功提取 {"action_type": "vote", "target_id": 3}
#   使用: LLM的决策（更智能）
#
# 估计改进效果：
#   - Fallback使用率：从 ~15% 降低到 ~5%
#   - 决策质量：提升（保留更多LLM的意图）
#   - 用户体验：改善（更少的机械式发言）
