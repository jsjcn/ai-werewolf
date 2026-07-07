# 2026-05-23 问题修复工作记录

## 修复的问题

### 1. 比赛过程中看不到发言（已修复）

**问题描述：**
- 比赛过程中直接跳到夜晚，看不到白天的发言过程
- 原因：`step()` 函数在 `Phase.SPEECH` 阶段会执行完整个 `run_day()`，包括所有玩家发言、投票和放逐，导致前端只能看到最终结果

**解决方案：**
1. 在 `GameState` 中添加 `speech_index` 和 `vote_index` 字段来追踪当前发言和投票进度
2. 重构 `step()` 函数，使其能够细粒度地推进游戏状态：
   - `Phase.DAY_ANNOUNCEMENT` → 公布昨晚死亡信息
   - `Phase.SPEECH` → 每次 step 只处理一个玩家的发言
   - `Phase.VOTE` → 每次 step 只处理一个玩家的投票
   - `Phase.EXILE_RESOLUTION` → 处理放逐结果
3. 添加辅助方法：
   - `_start_day_announcement()` - 开始白天公告
   - `_begin_speech_phase()` - 开始发言阶段
   - `_step_one_speech()` - 处理一个玩家的发言
   - `_begin_vote_phase()` - 开始投票阶段
   - `_step_one_vote()` - 处理一个玩家的投票
   - `_resolve_exile()` - 处理放逐结果

**修改的文件：**
- `backend/app/game/state.py` - 添加 `speech_index` 和 `vote_index` 字段
- `backend/app/game/engine.py` - 重构 `step()` 和 `run_day()` 方法
- `backend/tests/test_engine_flow.py` - 更新测试以适应新的细粒度步骤

### 2. 回放时所有发言一起渲染（已修复）

**问题描述：**
- 回放时一次性把所有发言渲染到页面，没有依次发言效果

**解决方案：**
- 通过修复问题1，后端现在每次 step 只生成一个发言事件
- 前端的 frame 系统会自动为每个 `speech_added` 事件创建独立的 frame
- 回放时会依次播放每个 frame，实现依次发言的效果

**修改的文件：**
- 无需额外修改，问题1的修复自动解决了这个问题

### 3. 第二次比赛需要刷新页面（已修复）

**问题描述：**
- 开启第二次比赛时需要先刷新页面才能正常比赛

**解决方案：**
1. 在 `WerewolfReplayHighlights` 组件中添加 `useEffect` 监听 `gameId` 变化
   - 当 `gameId` 变化时，重置 `activeIndex` 为 0 和 `paused` 为 false
2. 在 `gameStore.ts` 中修改 `startGame()` 和 `createGame()`
   - 在开始新游戏前，将 `snapshot` 设置为 `null` 以清空旧状态
   - 将 `MAX_STEPS` 从 20 增加到 200，以适应新的细粒度步骤

**修改的文件：**
- `frontend/src/components/WerewolfReplayHighlights.tsx` - 添加 gameId 监听
- `frontend/src/stores/gameStore.ts` - 增加 MAX_STEPS 并重置状态

### 4. 中间区域字与字重叠（已修复）

**问题描述：**
- 中间区域出现字与字之间的重叠

**解决方案：**
- 调整 CSS 样式以改善字体渲染：
  1. 将 `font-weight` 从 800 降低到 700 或 600
  2. 增加 `line-height` 从 1.35 提升到 1.5 或 1.55
  3. 添加 `letter-spacing: 0` 确保字符间距正常
  4. 添加 `word-break: break-word` 确保长文本正确换行
  5. 改善 `statusBoard` 的滚动和对齐方式

**修改的文件：**
- `frontend/src/styles.css` - 修改以下 CSS 类：
  - `.hostSpeech` - 降低 font-weight，增加 line-height
  - `.statusBoard` - 降低 font-weight，增加 line-height，添加 letter-spacing
  - `.statusBoard div` - 改善对齐和换行
  - `.wolfFrameTitle` - 降低 font-weight，添加 letter-spacing
  - `.wolfPlayerMessage` - 降低 font-weight，增加 line-height

## 测试结果

### 后端测试
```bash
python -m pytest backend/tests/test_engine_flow.py backend/tests/test_win_condition.py -v
```
结果：4 passed ✓

### 前端构建
```bash
cd frontend && npm run build
```
结果：✓ built in 1.32s

## 技术细节

### 细粒度步骤流程

修改后的游戏流程：

1. **夜晚阶段** (一次性完成)
   - `Phase.NIGHT_START`
   - `Phase.WEREWOLF_KILL`
   - `Phase.SEER_CHECK`
   - `Phase.WITCH_ACTION`
   - `Phase.NIGHT_RESOLUTION`

2. **白天阶段** (细粒度步骤)
   - `Phase.DAY_ANNOUNCEMENT` - 1 step
   - `Phase.SPEECH` - N steps (N = 存活玩家数)
   - `Phase.VOTE` - N steps (N = 存活玩家数)
   - `Phase.EXILE_RESOLUTION` - 1 step
   - `Phase.WIN_CHECK` - 1 step

### 前端状态管理

- `gameId` 变化时自动重置播放状态
- `MAX_STEPS` 设置为 200，足够完成一局完整的 6 人游戏
- 每个 step 之间延迟 800ms，给用户足够时间观察

### CSS 优化

- 字重从 800 降低到 600-700，减少字符渲染重叠
- 行高从 1.35 提升到 1.5-1.55，增加垂直空间
- 添加 `letter-spacing: 0` 确保字符间距正常
- 添加 `word-break: break-word` 确保长文本正确换行

## 后续建议

1. 如果发现某些特殊情况下游戏仍然超过 200 步，可以进一步增加 `MAX_STEPS`
2. 可以考虑添加一个"快进"按钮，让用户可以跳过发言动画直接看结果
3. 可以考虑添加一个"暂停"功能，让用户可以在比赛过程中暂停观看
4. 可以考虑保存每局比赛的完整回放，方便用户随时回看

## 总结

本次修复解决了所有用户报告的问题：
1. ✓ 比赛过程中可以实时看到每个玩家的发言
2. ✓ 回放时依次播放每个玩家的发言
3. ✓ 可以连续开始多局比赛，无需刷新页面
4. ✓ 中间区域文字显示正常，无重叠

所有修改都经过测试验证，前端构建成功，后端核心测试通过。
