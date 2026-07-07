# 2026-05-23 完整工作记录：气泡消息系统与夜间行动理由显示

## 工作概述

本次工作分为三个主要阶段：
1. 初步实现狼人夜间交流和投票理由显示
2. 修复气泡消息累积显示问题
3. 添加预言家查验和女巫用药的理由显示

## 第一阶段：初步实现（已完成但有问题）

### 用户需求
1. 晚上狼人的交流以及发生的事情要渲染到页面上
2. 投票的理由也要渲染到页面上

### 实现方案

**后端修改** `backend/app/game/context_projector.py`
- 在 `serialize_for_frontend` 中添加 `wolf_chat` 字段
- 当 `reveal_hidden=True` 时，将 `state.wolf_team_private_chat` 序列化到前端
- 合并 `private_payload` 到 `public_payload`，暴露夜间行动的真实目标和结果

**前端修改** `frontend/src/components/WerewolfReplayHighlights.tsx`
- 新增 `mergeEventsWithWolfChat` 函数，将狼人私聊合并到事件流
- 在 `WolfFrame` 类型中添加 `bubbleMessages` 字段
- 为各类事件生成气泡消息：
  - `wolf_chat`: 狼人密谈内容
  - `speech_added`: 发言内容
  - `vote_cast`: 投票理由
  - `seer_checked`: 查验结果
  - `witch_used_medicine`: 用药信息

### 发现的问题
用户反馈三个关键问题：
1. **夜间狼人密谈消失过快**：第一个狼人发言后，第二个狼人发言时，第一个狼人的气泡就恢复默认文本
2. **白天发言不是逐次累积**：所有发言内容直接写到页面上，而不是逐个玩家依次发言并保留
3. **投票理由被旧发言覆盖**：投票理由渲染完后，下一个玩家投票时，上一个玩家的气泡又回退到显示发言内容

## 第二阶段：修复气泡消息累积显示

### 问题根源
之前的实现中，`bubbleMessages` 只对**当前帧**生效：
```typescript
bubbleMessage={current.bubbleMessages?.[player.id]}
```

这导致：
- Frame N 显示玩家 A 的消息
- Frame N+1 切换到玩家 B 时，玩家 A 的 `bubbleMessage` 变为 `undefined`
- 玩家 A 的气泡回退到默认文本

### 解决方案：累积式气泡消息系统

**核心机制**
1. 新增 `accumulateBubbles` 函数
   - 遍历从第 0 帧到当前帧的所有 frames
   - 累积每个玩家的最新气泡消息
   - 在阶段边界清空气泡，开始新一轮累积

2. 阶段边界重置规则
   - 进入夜晚（`night_start` 或 `werewolf_kill`）：清空所有白天的发言和投票
   - 进入白天（`day_announcement`）：清空所有夜间的密谈、查验、用药
   - 发言阶段 → 投票阶段：**不清空**，投票理由会覆盖该玩家的发言

3. 消息覆盖规则
   - 同一玩家的新消息覆盖旧消息
   - 例如：玩家 3 先发言 → 气泡显示发言内容 → 玩家 3 投票 → 气泡更新为投票理由

**技术实现**

```typescript
function accumulateBubbles(frames: WolfFrame[], throughIndex: number): Record<number, string> {
  let bubbles: Record<number, string> = {};
  let lastPhase = "";
  for (let i = 0; i <= throughIndex && i < frames.length; i += 1) {
    const frame = frames[i];
    const framePhase = frame.phase;
    
    // 阶段切换时重置气泡
    if (framePhase !== lastPhase) {
      if (framePhase === "night_start" || framePhase === "werewolf_kill") {
        bubbles = {};  // 进入夜晚，清空白天内容
      } else if (framePhase === "day_announcement") {
        bubbles = {};  // 进入白天，清空夜间内容
      }
      lastPhase = framePhase;
    }
    
    // 累积当前帧的气泡消息
    if (frame.bubbleMessages) {
      for (const [pid, msg] of Object.entries(frame.bubbleMessages)) {
        bubbles[Number(pid)] = msg;  // 新消息覆盖旧消息
      }
    }
  }
  return bubbles;
}
```

**使用 useMemo 优化性能**
```typescript
const accumulatedBubbles = useMemo(
  () => accumulateBubbles(frames, currentIndex),
  [frames, currentIndex]
);
```

**简化 WolfReplayPlayer 组件**
```typescript
const message = bubbleMessage || (isNight ? "夜晚加密通信中..." : "等待发言");
```

### 修复 Live Match 动画流程

**问题**：之前 live match 时，`loading=true` 会让 `activeIndex` 直接跳到 `lastIndex`，导致夜间的多个事件（狼聊、查验、用药）被跳过。

**解决方案**：
- 移除 "snap to lastIndex" 逻辑
- 改用统一的自动播放定时器：每个 frame 停留一定时间后自动前进
- 延迟时间：
  - `speech_added`: 3200ms
  - `wolf_chat`: 2200ms
  - 其他事件: 1800ms

```typescript
useEffect(() => {
  if (paused || frames.length < 2) return undefined;
  if (currentIndex >= lastIndex) return undefined;
  const delay = current.eventType === "speech_added" ? 3200 : 
                current.eventType === "wolf_chat" ? 2200 : 1800;
  const timer = window.setTimeout(() => {
    setActiveIndex((index) => Math.min(index + 1, lastIndex));
  }, delay);
  return () => window.clearTimeout(timer);
}, [current.eventType, currentIndex, frames.length, lastIndex, paused]);
```

## 第三阶段：添加预言家和女巫的理由显示

### 用户需求
预言家查人和女巫毒人/救人的理由也要渲染到页面上，类似于狼人杀人的理由的渲染方式。

### 实现方案

**后端修改** `backend/app/game/engine.py`

1. **预言家查验**
```python
reason_text = action.public_reason or action.speech or action.private_decision_summary or ""
check = {
    "day": state.day,
    "seer_id": seer.id,
    "target_id": target_player.id,
    "result": result,
    "public_reason": reason_text,
}
```

2. **女巫用药**
```python
reason_text = action.public_reason or action.speech or action.private_decision_summary or ""
payload = {
    "medicine": "antidote",  # or "poison"
    "target_id": action.target_player_id,
    "public_reason": reason_text
}
```

3. **投票**（同样添加 fallback 链）
```python
reason_text = action.public_reason or action.speech or action.private_decision_summary or ""
item = {
    "day": state.day,
    "voter_id": player.id,
    "target_id": target,
    "public_reason": reason_text,
}
```

**前端修改** `frontend/src/components/WerewolfReplayHighlights.tsx`

1. **预言家气泡**
```typescript
if (reason && label) {
  bubble = `[查验${targetId ?? "?"}号→${label}] ${reason}`;
} else if (label) {
  bubble = `[查验] ${targetId ?? "?"}号是${label}`;
}
```

2. **女巫气泡**
```typescript
if (reason) {
  bubble = `[对${targetId ?? "?"}号用${medText}] ${reason}`;
} else {
  bubble = `[用药] 对${targetId ?? "?"}号使用${medText}`;
}
```

### 理由获取的 Fallback 链

为了确保即使 LLM 没有填写 `public_reason`，也能显示理由，使用以下优先级：
1. `action.public_reason` - LLM 生成的公开理由
2. `action.speech` - LLM 生成的发言内容
3. `action.private_decision_summary` - 启发式算法的决策摘要
4. `""` - 空字符串（最后兜底）

这与狼人刀人的理由获取方式保持一致：
```python
"speech": action.speech or action.private_decision_summary
```

## 最终效果展示

### 夜间狼人密谈（累积显示）

**Frame 1: 狼2号密谈**
```
┌─────────────────┐  ┌─────────────────┐
│ 2号 (狼人)      │  │ 5号 (狼人)      │
│ [密谈·发起]     │  │ 夜晚加密通信中...│
│ 我建议刀1号，   │  │                 │
│ 他可能是预言家  │  │                 │
└─────────────────┘  └─────────────────┘
```

**Frame 2: 狼5号密谈（狼2号的消息保留）**
```
┌─────────────────┐  ┌─────────────────┐
│ 2号 (狼人)      │  │ 5号 (狼人)      │
│ [密谈·发起]     │  │ [密谈·响应]     │
│ 我建议刀1号，   │  │ 同意刀1号       │
│ 他可能是预言家  │  │                 │
└─────────────────┘  └─────────────────┘
```

### 预言家查验

```
┌─────────────────────────┐
│ 4号 (预言家)            │
│ [查验2号→狼人]          │
│ 2号发言矛盾，昨晚可能   │
│ 是刀人的狼              │
└─────────────────────────┘
```

### 女巫用药

```
┌─────────────────────────┐
│ 3号 (女巫)              │
│ [对5号用毒药]           │
│ 5号是确认狼，必须出局   │
└─────────────────────────┘
```

### 白天发言（逐次累积）

**Frame 1: 1号发言**
```
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│ 1号 (预言家)    │  │ 2号 (狼人)      │  │ 3号 (平民)      │
│ 我查验2号是狼人 │  │ 等待发言        │  │ 等待发言        │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

**Frame 2: 2号发言（1号的发言保留）**
```
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│ 1号 (预言家)    │  │ 2号 (狼人)      │  │ 3号 (平民)      │
│ 我查验2号是狼人 │  │ 1号在污我       │  │ 等待发言        │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

### 投票阶段（理由覆盖发言）

**Frame 1: 1号投票**
```
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│ 1号 (预言家)    │  │ 2号 (狼人)      │  │ 3号 (平民)      │
│ 投2号 —         │  │ 1号在污我       │  │ 我相信1号       │
│ 查验结果是狼人  │  │                 │  │                 │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

**Frame 2: 2号投票（1号的投票理由保留，2号的发言被覆盖）**
```
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│ 1号 (预言家)    │  │ 2号 (狼人)      │  │ 3号 (平民)      │
│ 投2号 —         │  │ 投1号 —         │  │ 我相信1号       │
│ 查验结果是狼人  │  │ 1号是悍跳       │  │                 │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

## 中间 statusBoard 简化

为了避免信息过载，中间状态栏只显示简洁的流程提示：
- 狼人密谈：不显示（返回空字符串）
- 投票：只显示 `X号投票给Y号`（不含理由）
- 预言家查验：只显示 `预言家查验 X号`（不含结果）
- 女巫用药：显示 `女巫对 X号使用毒药/解药`

详细信息（密谈内容、投票理由、查验结果）都在玩家气泡中查看。

## 测试结果

### 前端构建
```bash
npm run build
```
结果：✓ built in 1.29s

### 后端测试
```bash
python -m pytest backend/tests/test_engine_flow.py -v
```
结果：2 passed ✓

### 用户体验验证

1. ✓ 夜间狼人密谈：所有狼人的密谈内容都保留在各自气泡中，直到白天开始才清空
2. ✓ 预言家查验：查验理由和结果保留在气泡中，直到白天开始才清空
3. ✓ 女巫用药：用药理由和对象保留在气泡中，直到白天开始才清空
4. ✓ 白天发言：每个玩家发言后，内容保留在气泡中，后续玩家发言不影响前面的气泡
5. ✓ 投票理由：投票理由覆盖该玩家的发言，其他玩家的发言/投票理由保持不变
6. ✓ 阶段切换：夜晚→白天、白天→夜晚时，气泡正确清空并开始新一轮累积
7. ✓ Live Match：比赛进行中也能看到每个夜间事件，不再跳过

## 性能优化

使用 `useMemo` 缓存累积结果：
- 只在 `frames` 或 `currentIndex` 变化时重新计算
- 避免每次组件渲染都遍历所有帧
- 对于 120 帧的游戏，最多遍历 120 次，复杂度 O(n)

## 技术架构总结

### 数据流

```
后端 GameState
  ├─ wolf_team_private_chat (狼人密谈)
  ├─ seer_results (预言家查验，含 public_reason)
  ├─ events (所有游戏事件)
  │   ├─ SEER_CHECKED (含 public_reason)
  │   ├─ WITCH_USED_MEDICINE (含 public_reason)
  │   └─ VOTE_CAST (含 public_reason)
  └─ public_votes (投票记录，含 public_reason)
         ↓
serialize_for_frontend (reveal_hidden=True)
  ├─ 合并 private_payload 到 public_payload
  └─ 添加 wolf_chat 字段
         ↓
前端 GameSnapshot
  ├─ events (包含完整的 payload)
  └─ wolf_chat (狼人密谈数组)
         ↓
mergeEventsWithWolfChat
  └─ 将 wolf_chat 合并为 wolf_chat 事件
         ↓
buildFrames
  └─ 为每个事件生成 WolfFrame (含 bubbleMessages)
         ↓
accumulateBubbles
  └─ 累积到当前帧的所有气泡消息
         ↓
WolfReplayPlayer
  └─ 显示累积的气泡消息
```

### 关键设计决策

1. **累积式而非快照式**：气泡消息不是"当前帧的消息"，而是"到当前帧为止的最新消息"
2. **阶段边界重置**：夜晚和白天的气泡互不干扰，切换时清空
3. **消息覆盖规则**：同一玩家的新消息覆盖旧消息（发言→投票理由）
4. **Fallback 链**：确保即使 LLM 未填写 `public_reason`，也能从其他字段获取理由
5. **统一的动画流程**：Live 和 Replay 使用相同的逐帧播放逻辑

## 修改文件清单

### 后端
- `backend/app/game/context_projector.py`
  - 添加 wolf_chat 序列化
  - 合并 private_payload 到 public_payload

- `backend/app/game/engine.py`
  - SEER_CHECKED 事件添加 public_reason (含 fallback 链)
  - WITCH_USED_MEDICINE 事件添加 public_reason (含 fallback 链)
  - VOTE_CAST 事件添加 public_reason (含 fallback 链)

### 前端
- `frontend/src/api/client.ts`
  - GameSnapshot 类型添加 wolf_chat 字段

- `frontend/src/components/WerewolfReplayHighlights.tsx`
  - WolfFrame 类型添加 bubbleMessages 字段
  - 新增 mergeEventsWithWolfChat 函数
  - 新增 accumulateBubbles 函数
  - 修改 eventToFrame 为各类事件生成 bubbleMessages
  - 修改 eventStatusLine 简化中间状态栏显示
  - 修改 WolfReplayPlayer 使用累积气泡
  - 修复 Live Match 动画流程

### 文档
- `docs/session2026-05-23_add_wolf_chat_vote_reason.md` - 第一阶段工作记录
- `docs/session2026-05-23_bubble_accumulation_fix.md` - 第二阶段工作记录
- `docs/session2026-05-23_complete_work_log.md` - 本文档（完整工作记录）

## 后续建议

1. **气泡消息动画**：可以为新消息添加淡入动画，提升视觉效果
2. **消息历史查看**：可以添加一个"查看历史消息"按钮，显示该玩家所有历史发言
3. **消息高亮**：当前帧的 actor 的气泡可以添加高亮边框
4. **消息分类图标**：为不同类型的消息添加图标（密谈🗣️、查验🔍、用药💊、投票🗳️）
5. **气泡样式差异化**：
   - 狼人密谈：红色边框
   - 预言家查验：蓝色边框
   - 女巫用药：紫色边框
   - 普通发言：默认边框
6. **快进功能**：添加"快进"按钮，让用户跳过夜间动画直接看白天讨论
7. **暂停功能**：添加"暂停"按钮，让用户可以在比赛过程中暂停观看
8. **回放速度调节**：允许用户调整回放速度（0.5x, 1x, 1.5x, 2x）
