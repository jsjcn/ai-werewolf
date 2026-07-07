"""
智能JSON提取器 - 改进方案

这个模块展示了如何从LLM输出中智能提取JSON
"""
import json
import re
from typing import Optional, Tuple


class SmartJSONExtractor:
    """智能JSON提取器，处理各种边界情况"""

    def extract_json(self, text: str) -> Tuple[Optional[dict], str]:
        """
        从文本中提取JSON

        Returns:
            (parsed_dict, error_message)
        """
        # 策略1：直接解析（最快）
        try:
            return json.loads(text), ""
        except json.JSONDecodeError:
            pass

        # 策略2：提取代码块中的JSON
        # ```json ... ``` 或 ```{...}```
        code_block_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
        match = re.search(code_block_pattern, text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1)), ""
            except json.JSONDecodeError:
                pass

        # 策略3：提取第一个完整的JSON对象
        # 找到第一个 { 和对应的 }
        json_obj = self._extract_first_json_object(text)
        if json_obj:
            try:
                return json.loads(json_obj), ""
            except json.JSONDecodeError:
                pass

        # 策略4：尝试修复常见错误
        fixed = self._try_fix_common_errors(text)
        if fixed:
            try:
                return json.loads(fixed), ""
            except json.JSONDecodeError:
                pass

        return None, "无法从输出中提取有效的JSON"

    def _extract_first_json_object(self, text: str) -> Optional[str]:
        """提取第一个完整的JSON对象"""
        start = text.find('{')
        if start == -1:
            return None

        # 使用栈匹配括号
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
                    return text[start:i+1]

        return None

    def _try_fix_common_errors(self, text: str) -> Optional[str]:
        """尝试修复常见的JSON错误"""
        # 移除注释
        text = re.sub(r'//.*?$', '', text, flags=re.MULTILINE)
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)

        # 移除尾部逗号
        text = re.sub(r',(\s*[}\]])', r'\1', text)

        # 尝试补全缺失的括号
        open_braces = text.count('{')
        close_braces = text.count('}')
        if open_braces > close_braces:
            text += '}' * (open_braces - close_braces)

        return text


# 使用示例
if __name__ == "__main__":
    extractor = SmartJSONExtractor()

    # 测试案例1：混合内容
    test1 = """
    好的，我来分析一下。根据当前局势：
    {
      "action_type": "vote",
      "target_id": 3,
      "confidence": 0.8
    }
    这是我的理由...
    """
    result, error = extractor.extract_json(test1)
    print("测试1:", result)

    # 测试案例2：代码块
    test2 = """
    ```json
    {
      "action_type": "speech",
      "speech": "我怀疑P3"
    }
    ```
    """
    result, error = extractor.extract_json(test2)
    print("测试2:", result)

    # 测试案例3：带注释
    test3 = """
    {
      "action_type": "vote",  // 投票行动
      "target_id": 3,
      "confidence": 0.8,  // 尾部逗号
    }
    """
    result, error = extractor.extract_json(test3)
    print("测试3:", result)

    # 测试案例4：不完整
    test4 = """
    {
      "action_type": "vote",
      "target_id": 3
    // 缺少结束括号
    """
    result, error = extractor.extract_json(test4)
    print("测试4:", result)
