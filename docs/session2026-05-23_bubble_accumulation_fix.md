# 2026-05-23 修复气泡消息累积显示

## 用户反馈的问题

在上一版实现中，虽然狼人密谈、投票理由等信息已经显示在玩家气泡中，但存在以下问题：

1. **夜间狼人密谈消失过快**：第一个狼人发言后，第二个狼人发言时，第一个狼人的气泡就恢复默认文本，观赛者还没看完就消失了。预言家查验、女巫用药同理。

2. **白天发言不是逐次累积**：所有发言内容直接写到页面上，而不是逐个玩家依次发言并保留在各自气泡中。

3. **投票理由被旧发言覆盖**：当前玩家投票理由渲染完后，轮到下一个玩家投票时，上一个玩家的气泡又回退到显示发言内容，投票理由消失了。

## 问题根源

之前的实现中，`bubbleMessages` 只对**当前帧**生效：
```typescript
bubbleMessage={current.bubbleMessages?.[player.id]}
```

这导致：
- Frame N 显示玩家 A 的消息
- Frame N+1 切换到玩家 B 时，玩家 A 的 `bubbleMessage` 变为 `undefined`
- 玩家 A 的气泡回退到 `speech` 或默认文本

## 解决方案

改为**累积式气泡消息系统**：每个玩家显示他**从游戏开始到当前帧为止最后一次有内容的事件**。

### 核心机制

1. **新增 `accumulateBubbles` 函数**
   - 遍历从第 0 帧到当前帧的所有 frames
   - 累积每个玩家的最新气泡消息
   - 在阶段边界（夜晚开始、白天开始）清空气泡，开始新一轮累积

2. **阶段边界重置规则**
   - 进入夜晚（`night_start` 或 `werewolf_kill`）：清空所有白天的发言和投票
   - 进入白天（`day_announcement`）：清空所有夜间的密谈、查验、用药
   - 发言阶段 → 投票阶段：**不清空**，投票理由会覆盖该玩家的发言，其他玩家保留发言

3. **消息覆盖规则**
   - 同一玩家的新消息覆盖旧消息
   - 例如：玩家 3 先发言 → 气泡显示发言内容 → 玩家 3 投票 → 气泡更新为投票理由

## 技术实现

### `accumulateBubbles` 函数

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

### 使用 `useMemo` 优化性能

```typescript
const accumulatedBubbles = useMemo(
  () => accumulateBubbles(frames, currentIndex),
  [frames, currentIndex]
);
```

只在 `frames` 或 `currentIndex` 变化时重新计算，避免每次渲染都遍历所有帧。

### 传递累积气泡到玩家组件

```typescript
<WolfReplayPlayer
  key={player.id}
  player={player}
  index={index}
  active={current.actorId === player.id}
  target={current.targetId === player.id}
  isNight={isNight}
  bubbleMessage={accumulatedBubbles[player.id]}
/>
```

### 简化 `WolfReplayPlayer` 组件

移除 `speech` prop，只保留 `bubbleMessage`：
```typescript
const message = bubbleMessage || (isNight ? "夜晚加密通信中..." : "等待发言");
```

## 效果演示

### 夜间狼人密谈（累积显示）

**Frame 1: 狼2号密谈**
```
┌─────────────────┐  ┌─────────────────┐
│ 2号 (狼人)      │  │ 5号 (狼人)      │
│ [密谈·发起]     │  │ 夜晚加密通信中...│
│ 我建议刀1号     │  │                 │
└─────────────────┘  └─────────────────┘
```

**Frame 2: 狼5号密谈（狼2号的消息保留）**
```
┌─────────────────┐  ┌─────────────────┐
│ 2号 (狼人)      │  │ 5号 (狼人)      │
│ [密谈·发起]     │  │ [密谈·响应]     │
│ 我建议刀1号     │  │ 同意刀1号       │
└─────────────────┘  └─────────────────┘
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

**Frame 3: 3号发言（前两个发言都保留）**
```
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│ 1号 (预言家)    │  │ 2号 (狼人)      │  │ 3号 (平民)      │
│ 我查验2号是狼人 │  │ 1号在污我       │  │ 我相信1号       │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

### 投票阶段（理由覆盖发言）

**Frame 1: 1号投票（发言被投票理由覆盖）**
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

## 测试结果

### 前端构建
```bash
npm run build
```
结果：✓ built in 1.35s

### 用户体验验证

1. ✓ 夜间狼人密谈：所有狼人的密谈内容都保留在各自气泡中，直到白天开始才清空
2. ✓ 预言家查验/女巫用药：查验结果和用药信息保留在气泡中，直到白天开始才清空
3. ✓ 白天发言：每个玩家发言后，内容保留在气泡中，后续玩家发言不影响前面的气泡
4. ✓ 投票理由：投票理由覆盖该玩家的发言，其他玩家的发言/投票理由保持不变
5. ✓ 阶段切换：夜晚→白天、白天→夜晚时，气泡正确清空并开始新一轮累积

## 性能优化

使用 `useMemo` 缓存累积结果：
- 只在 `frames` 或 `currentIndex` 变化时重新计算
- 避免每次组件渲染都遍历所有帧
- 对于 120 帧的游戏，最多遍历 120 次，复杂度 O(n)

## 后续建议

1. **气泡消息动画**：可以为新消息添加淡入动画，提升视觉效果
2. **消息历史查看**：可以添加一个"查看历史消息"按钮，显示该玩家所有历史发言
3. **消息高亮**：当前帧的 actor 的气泡可以添加高亮边框
4. **消息分类图标**：为不同类型的消息添加图标（密谈🗣️、查验🔍、用药💊、投票🗳️）

## 修改文件清单

- `frontend/src/components/WerewolfReplayHighlights.tsx`
  - 新增 `accumulateBubbles` 函数
  - 使用 `useMemo` 计算累积气泡
  - 简化 `WolfReplayPlayer` 组件，移除 `speech` prop
  - 传递 `accumulatedBubbles[player.id]` 到玩家组件
- `docs/session2026-05-23_bubble_accumulation_fix.md` - 本文档
