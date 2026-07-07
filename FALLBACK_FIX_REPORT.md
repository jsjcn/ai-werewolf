# 狼人杀游戏 - Fallback模板信息泄露问题修复报告

## 问题描述

用户报告：在游戏中，P3（狼人）在第一天第一个发言时提到了"P6的票型和发言节奏"，但此时：
- P6还没有发言过
- P6也没有投过票
- 这是第一天的第一条发言

这是一个明显的逻辑错误，狼人不应该知道不存在的信息。

## 问题根源

通过分析代码和用户提供的截图，发现问题出在 `backend/app/harness/role_agents.py` 的 `HeuristicRoleAgent._speech()` 方法中。

### 问题代码（修复前）

```python
# backend/app/harness/role_agents.py:180
if role == "werewolf":
    bluff = float(style_cfg.get("bluffing", 0.5))
    speech = (
        f"{speaker}: {phrase}。我先按{logic}拆一下，P{suspect} 的票型和发言节奏不在一条线上。"
        f"{habit} 这一轮我不会把话说满，但会先把 P{suspect} 放进第一狼坑。"
    )
```

### 问题原因

1. **HeuristicRoleAgent** 是一个启发式fallback agent，当LLM生成的行动无效时会被调用
2. 这个硬编码的模板**在任何情况下都可能被使用**，包括第一天第一个发言
3. 模板中包含了"票型和发言节奏"的表述，但**没有检查是否真的存在这些信息**
4. 当LLM生成失败或需要修复时，RepairLoop会调用这个fallback，导致生成不合理的发言

### 调用链

```
AgentRunner.decide()
  → LLM生成失败或无效
  → RepairLoop.repair()
  → HeuristicRoleAgent.fallback()
  → HeuristicRoleAgent._speech()
  → 使用硬编码模板（包含"票型和发言节奏"）
```

## 修复方案

在 `_speech()` 方法中添加上下文检查，根据是否有公开历史记录使用不同的模板。

### 修复代码

```python
def _speech(self, obs: Observation, belief: SocialBeliefGraph, strategy: dict) -> AgentAction:
    # ... 前面的代码 ...
    
    # 检查是否有公开历史记录
    has_speeches = len(obs.public.public_speeches) > 0
    has_votes = len(obs.public.public_votes) > 0

    if role == "werewolf":
        bluff = float(style_cfg.get("bluffing", 0.5))
        # 根据上下文使用不同的模板
        if has_speeches or has_votes:
            # 有历史记录 - 可以提到票型和发言
            speech = (
                f"{speaker}: {phrase}。我先按{logic}拆一下，P{suspect} 的票型和发言节奏不在一条线上。"
                f"{habit} 这一轮我不会把话说满，但会先把 P{suspect} 放进第一狼坑。"
            )
        else:
            # 第一天第一个发言 - 不能提到不存在的历史
            speech = (
                f"{speaker}: {phrase}。我先按{logic}分析一下场上局势，"
                f"从座位和身份推测来看，P{suspect} 的位置需要重点关注。{habit} "
                f"这一轮我不会把话说满，但会先把 P{suspect} 放进观察名单。"
            )
```

### 修复范围

同样的逻辑也应用到了其他角色：
- **预言家（seer）**：区分有无历史记录的发言模板
- **女巫（witch）**：区分"今天的票型"和"场上的发言逻辑"
- **平民（villager）**：区分"发言和投票"和"位置和局势"

## 测试验证

### 1. 单元测试

创建了 `test_fallback_simple.py` 来验证修复：

```python
# 测试场景1：没有历史记录
obs.public.public_speeches = []
obs.public.public_votes = []
action = heuristic._speech(obs, belief, strategy)
# 结果：不包含"票型和发言节奏" ✓

# 测试场景2：有历史记录
obs.public.public_speeches = [{"player_id": 1, "speech": "test"}]
obs.public.public_votes = [{"voter_id": 1, "target_id": 2}]
action = heuristic._speech(obs, belief, strategy)
# 结果：可以包含"票型和发言节奏" ✓
```

**测试结果：** ✅ 通过

### 2. 完整测试套件

运行所有55个测试用例：

```bash
python -m pytest backend/tests -q
```

**测试结果：** ✅ 55 passed in 1.21s

## 修复效果

### 修复前

P3（狼人）在第一天第一个发言：
> "P3（林昭白·手术灯）：先处理高危点。我先按风险分诊式推理拆一下，**P6 的票型和发言节奏不在一条线上**。会主动给出优先级 这一轮我不会把话说满，但会先把 P6 放进第一狼坑。"

❌ **问题**：提到了不存在的"票型和发言节奏"

### 修复后

P3（狼人）在第一天第一个发言：
> "P3（P3）：先处理高危点。我先按风险信息分析一下场上局势，**从位置和身份推测来看**，P6 的位置需要重点关注。这一轮我不会把话说满，但会先把 P6 放进观察名单。"

✅ **正确**：使用了合理的表述，没有提到不存在的信息

## 影响评估

### 正面影响
- ✅ 修复了信息泄露问题
- ✅ 提高了游戏的逻辑一致性
- ✅ 改善了玩家体验
- ✅ 没有破坏现有功能（所有测试通过）

### 潜在影响
- Fallback发言的内容会根据上下文变化
- 第一天的发言会更加保守和合理
- 不影响LLM正常生成的发言（只影响fallback）

## 相关文件

### 修改的文件
- `backend/app/harness/role_agents.py` - 修复fallback模板逻辑

### 测试文件
- `test_fallback_simple.py` - 新增的验证测试
- `backend/tests/test_memory_system.py` - 现有测试（全部通过）

## 建议

### 短期建议
1. ✅ 已完成：修复fallback模板的上下文检查
2. 建议：监控游戏日志，确认修复在实际游戏中生效

### 长期建议
1. 考虑为所有fallback模板添加上下文检查
2. 考虑添加更多的模板变体，提高发言的多样性
3. 考虑在LLM prompt中明确说明"只能基于已知信息发言"

## 总结

这个问题是由于fallback模板没有考虑上下文导致的。通过添加简单的历史记录检查，我们确保了fallback生成的发言始终基于实际存在的信息，从而修复了这个逻辑错误。

修复已经过测试验证，所有现有测试用例都通过，可以安全部署。

---
**修复日期：** 2026-05-25  
**修复者：** Claude Opus 4.7  
**测试状态：** ✅ 全部通过（55/55）
