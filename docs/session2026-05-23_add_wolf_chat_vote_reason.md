# 2026-05-23 添加狼人夜间交流和投票理由显示（修订版）

## 用户需求

比赛过程中：
1. 晚上狼人的交流以及发生的事情要渲染到页面上
2. 投票的理由也要渲染到页面上
3. **修订**：狼人交流和投票理由应该显示在各自玩家的对话框中，而不是中间的 statusBoard
4. **修订**：比赛阶段（live match）也要能看到夜间操作，不能只有回放才显示

## 实现方案

### 后端修改

**文件：`backend/app/game/context_projector.py`**

1. 在 `serialize_for_frontend` 函数中添加 `wolf_chat` 字段：
   - 当 `reveal_hidden=True` 时，将 `state.wolf_team_private_chat` 序列化到前端
   - 每条狼人私聊包含：`day`, `wolf_id`, `speaker_role`, `speech`, `target`

2. 增强事件 payload 暴露：
   - 当 `reveal_hidden=True` 时，将 `private_payload` 和 `payload` 合并到 `public_payload`
   - 这样前端可以看到夜间行动的真实目标（狼刀目标、预言家查验结果、女巫用药对象）

### 前端修改

**文件：`frontend/src/api/client.ts`**
- 在 `GameSnapshot` 类型中添加 `wolf_chat?: Array<Record<string, unknown>>`

**文件：`frontend/src/components/WerewolfReplayHighlights.tsx`**

#### 1. 玩家气泡消息系统

- 在 `WolfFrame` 类型中添加 `bubbleMessages?: Record<number, string>` 字段
- 每个 frame 可以为特定玩家指定当前帧要显示的气泡内容
- `WolfReplayPlayer` 组件优先显示 `bubbleMessage`，其次是 `speech`，最后是默认文本

#### 2. 合并狼人私聊到事件流

- 新增 `mergeEventsWithWolfChat` 函数
- 在 `night_kill_selected` 事件之前插入该夜所有狼人私聊
- 每条私聊作为独立的 `wolf_chat` 事件

#### 3. 各类事件的气泡消息

**狼人密谈 (wolf_chat)**
- 气泡显示：`[密谈·发起/响应] 发言内容`
- 只在发言狼人的气泡中显示
- 中间 statusBoard 不显示（返回空字符串）

**玩家发言 (speech_added)**
- 气泡显示：完整发言内容
- 中间 statusBoard 显示：`X号正在发言`

**投票 (vote_cast)**
- 气泡显示：`投X号 — 理由`（如果有理由）或 `投X号`
- 中间 statusBoard 显示：`X号投票给Y号`（不含理由）

**预言家查验 (seer_checked)**
- 气泡显示：`[查验] X号是狼人/好人`
- 中间 statusBoard 显示：`预言家查验 X号`（不含结果）

**女巫用药 (witch_used_medicine)**
- 气泡显示：`[用药] 对X号使用毒药/解药`
- 中间 statusBoard 显示：`女巫对 X号使用毒药/解药`

#### 4. 修复 live match 动画流程

**问题**：之前 live match 时，`loading=true` 会让 `activeIndex` 直接跳到 `lastIndex`，导致夜间的多个事件（狼聊、查验、用药）被跳过，只看到最后一帧。

**解决方案**：
- 移除 "snap to lastIndex" 逻辑
- 改用统一的自动播放定时器：每个 frame 停留一定时间后自动前进到下一帧
- 延迟时间：
  - `speech_added`: 3200ms（发言需要更多阅读时间）
  - `wolf_chat`: 2200ms（密谈内容较短）
  - 其他事件: 1800ms
- 无论 live 还是 replay，都使用相同的帧推进逻辑

## 技术细节

### 狼人私聊事件结构

后端 `wolf_team_private_chat` 中每条记录：
```python
{
    "day": 1,
    "wolf_id": 2,
    "speaker_role": "initiator" | "responder",
    "speech": "我建议刀1号...",
    "target": 1
}
```

前端合成的 `wolf_chat` 事件：
```typescript
{
    id: "wolfchat-1-0",
    event_type: "wolf_chat",
    day: 1,
    phase: "werewolf_kill",
    actor_id: 2,
    target_id: 1,
    public_payload: {
        speech: "我建议刀1号...",
        target: 1,
        speaker_role: "initiator"
    }
}
```

### 气泡消息优先级

`WolfReplayPlayer` 组件的消息显示逻辑：
```typescript
const message = bubbleMessage || (isNight ? "夜晚加密通信中..." : speech || "等待发言");
```

1. **bubbleMessage**（最高优先级）：当前帧为该玩家指定的消息（狼聊/投票理由/技能行动）
2. **isNight + 默认**：夜间显示 "夜晚加密通信中..."
3. **speech**：白天发言内容
4. **默认**："等待发言"

### 中间 statusBoard 简化

- 移除狼人密谈内容（`wolf_chat` 返回空字符串，不在 statusBoard 显示）
- 移除投票理由（只显示 `X号投票给Y号`）
- 移除查验结果（只显示 `预言家查验 X号`）
- 保留简洁的流程提示，详细信息在玩家气泡中查看

### Live Match 动画流程

**旧逻辑（有问题）**：
```typescript
useEffect(() => {
  if (loading || !hasGameEnded) {
    setActiveIndex(lastIndex);  // 直接跳到最新帧
  }
}, [hasGameEnded, lastIndex, loading]);
```

**新逻辑（修复后）**：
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

现在 live match 和 replay 使用相同的逐帧播放逻辑，每个事件都能被看到。

## 测试结果

### 前端构建
```bash
cd frontend && npm run build
```
结果：✓ built in 1.43s

### 后端测试
```bash
python -m pytest backend/tests/test_engine_flow.py -v -k "test_step_alternates"
```
结果：1 passed ✓

## 用户体验改进

1. **玩家气泡显示详细信息**：
   - 狼人气泡显示密谈内容和角色（发起/响应）
   - 投票玩家气泡显示投票目标和理由
   - 预言家气泡显示查验结果
   - 女巫气泡显示用药对象和类型

2. **中间区域保持简洁**：
   - statusBoard 只显示流程提示，不显示详细内容
   - 避免信息过载，用户可以通过玩家气泡查看细节

3. **Live Match 完整播放**：
   - 比赛进行中也能看到每个夜间事件
   - 狼人密谈、预言家查验、女巫用药逐个播放
   - 不再跳过夜间细节直接到白天

4. **时序完整性**：
   - 狼人私聊按时间顺序插入事件流
   - 每个事件都有合适的停留时间
   - 保持叙事连贯性

## 视觉效果示例

### 夜间狼人密谈
```
┌─────────────────┐
│ 2号 (狼人)      │
│ [密谈·发起]     │
│ 我建议刀1号，   │
│ 他可能是预言家  │
└─────────────────┘
```

### 白天投票
```
┌─────────────────┐
│ 3号 (平民)      │
│ 投5号 —         │
│ 5号发言矛盾，   │
│ 疑似狼人        │
└─────────────────┘
```

### 预言家查验
```
┌─────────────────┐
│ 4号 (预言家)    │
│ [查验]          │
│ 2号是狼人       │
└─────────────────┘
```

## 后续建议

1. 可以为不同类型的气泡消息添加不同的边框颜色：
   - 狼人密谈：红色边框
   - 预言家查验：蓝色边框
   - 女巫用药：紫色边框
   - 普通发言：默认边框

2. 可以添加气泡消息的淡入淡出动画，提升视觉效果

3. 可以在气泡中添加小图标标识消息类型（密谈/查验/用药）

4. 可以添加"快进"按钮，让用户跳过夜间动画直接看白天讨论

## 修改文件清单

- `backend/app/game/context_projector.py` - 添加 wolf_chat 序列化和 payload 合并
- `frontend/src/api/client.ts` - 添加 wolf_chat 类型定义
- `frontend/src/components/WerewolfReplayHighlights.tsx` - 气泡消息系统、合并狼聊、修复 live match 动画流程
- `docs/session2026-05-23_add_wolf_chat_vote_reason.md` - 本文档（修订版）

