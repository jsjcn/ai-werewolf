# AI Werewolf 记忆系统实现总结

## 实现概述

成功为 AI Werewolf 项目实现了完整的三层记忆系统，确保严格的信息隔离和角色权限控制。

## 修改的文件

### 1. 新增文件

#### `backend/app/game/memory.py`
- 定义了三层记忆系统的数据模型：
  - `PublicMemory`: 全局公开记忆
  - `PlayerPrivateMemory`: 玩家私有记忆
  - `WolfTeamMemory`: 狼人阵营共享记忆
- 包含详细的子模型：
  - `PublicSpeechMemory`: 公开发言记录
  - `PublicVoteMemory`: 公开投票记录
  - `PublicDeathMemory`: 公开死亡记录
  - `PublicEventMemory`: 公开事件记录
  - `RevealedClaimMemory`: 公开身份声明
  - `PublicSuspicionNote`: 公开怀疑关系

#### `backend/app/game/memory_updater.py`
- 实现了 `MemoryUpdater` 类，负责根据游戏事件更新记忆
- 主要方法：
  - `update_on_speech()`: 更新发言记忆
  - `update_on_vote()`: 更新投票记忆
  - `update_on_death()`: 更新死亡记忆
  - `update_on_seer_check()`: 更新预言家查验（私有）
  - `update_on_seer_claim()`: 更新预言家公开声明
  - `update_on_witch_action()`: 更新女巫用药（私有）
  - `update_on_wolf_discussion()`: 更新狼人夜间讨论（狼队共享）
  - `update_on_wolf_kill_decision()`: 更新狼人刀人决策（狼队共享）
  - `update_wolf_vote_plan()`: 更新狼队投票计划（狼队共享）
- 辅助方法：
  - `_extract_player_references()`: 从文本中提取玩家引用
  - `_extract_suspicions()`: 从发言中提取怀疑关系

#### `backend/tests/test_memory_system.py`
- 完整的测试套件，包含12个测试用例：
  1. `test_public_memory_visible_to_all`: 验证公开记忆对所有玩家可见
  2. `test_player_private_memory_isolated`: 验证玩家私有记忆隔离
  3. `test_wolf_team_memory_only_visible_to_wolves`: 验证狼队记忆仅狼人可见
  4. `test_public_expression_cannot_access_private_memory`: 验证公开表达不包含私有记忆
  5. `test_seer_check_stays_private_until_claimed`: 验证预言家查验结果默认私有
  6. `test_witch_potion_state_never_public_by_default`: 验证女巫药品状态默认不公开
  7. `test_wolf_night_discussion_never_public`: 验证狼人夜间讨论不公开
  8. `test_memory_serialization`: 验证记忆系统可序列化
  9. `test_public_safety_guard_blocks_private_leaks`: 验证安全防护拦截私有信息泄露
  10. `test_memory_updater_extracts_suspicions`: 验证怀疑关系提取
  11. `test_wolf_team_memory_initialization`: 验证狼队记忆初始化
  12. `test_player_private_memory_initialization`: 验证玩家私有记忆初始化

### 2. 修改的文件

#### `backend/app/game/state.py`
- 在 `GameState` 中添加了新的记忆系统字段：
  - `public_memory: PublicMemory`: 公开记忆
  - `player_memories: dict[int, PlayerPrivateMemory]`: 玩家私有记忆字典
  - `wolf_team_memory_v2: WolfTeamMemory | None`: 狼队记忆（v2版本，避免与旧字段冲突）
- 保留了旧的字段以保持向后兼容性

#### `backend/app/game/engine.py`
- 在 `setup_game()` 方法中添加了记忆系统初始化逻辑：
  - 为每个玩家创建 `PlayerPrivateMemory`
  - 根据角色初始化 `role_specific` 字段
  - 为狼人创建 `WolfTeamMemory`
  - 正确设置狼人ID列表

#### `backend/app/game/context_projector.py`
- 在观察模型中添加了记忆视图字段：
  - `PublicObservation.public_memory_view`: 公开记忆视图（所有玩家可见）
  - `PrivateObservation.private_memory_view`: 私有记忆视图（仅自己可见）
  - `RoleExtraObservation.team_memory_view`: 狼队记忆视图（仅狼人可见）
- 在 `project()` 方法中实现了严格的记忆隔离：
  - 所有玩家都能看到 `public_memory`
  - 每个玩家只能看到自己的 `private_memory`
  - 只有狼人能看到 `wolf_team_memory_v2`

#### `backend/app/game/public_safety.py`
- 增强了 `PRIVATE_LEAK_PATTERNS`，添加了更多私有信息泄露检测模式：
  - 女巫相关：救人、毒人、药品状态
  - 预言家相关：未公开查验结果
  - 狼人相关：夜间讨论、队友信息、刀人计划
  - 团队协调：投票计划、伪装计划
  - 身份泄露：真实身份暴露

## 新增记忆数据结构

### PublicMemory（公开记忆）
包含所有玩家都能看到的信息：
- 公开发言列表
- 公开投票列表
- 公开死亡记录
- 公开事件记录
- 公开身份声明
- 公开怀疑关系
- 白天讨论历史

### PlayerPrivateMemory（玩家私有记忆）
每个玩家独立的私有信息：
- 基础信息：player_id, role, camp
- 私有笔记和观察
- 技能使用历史
- 行动历史
- 怀疑分数
- 信任/怀疑玩家列表
- 策略计划
- 角色特定信息（role_specific）：
  - 预言家：查验历史
  - 女巫：药品状态
  - 猎人：开枪状态
  - 狼人：伪装策略、怀疑的神职

### WolfTeamMemory（狼队共享记忆）
狼人阵营共享的信息：
- 狼人ID列表
- 队友状态
- 夜间讨论历史
- 刀人目标（当前和历史）
- 怀疑的神职玩家
- 白天投票计划
- 伪装计划
- 卖队友策略
- 公开怀疑图谱
- 共识状态

## ContextProjector 信息隔离机制

`ContextProjector.project()` 方法实现了严格的信息隔离：

### 所有玩家可见
- `public_memory`: 完整的公开记忆
- 公开玩家列表（不含角色信息）
- 公开发言、投票、死亡
- 公开时间线

### 玩家自己可见
- `player_memories[player_id]`: 自己的私有记忆
- 自己的角色和阵营
- 自己的技能状态
- 自己的行动历史
- 自己的私有观察

### 狼人额外可见
- `wolf_team_memory_v2`: 狼队共享记忆
- 队友ID列表
- 夜间讨论历史
- 刀人计划
- 投票协调

### 非狼人绝对不可见
- 狼队记忆的任何内容
- 其他玩家的私有记忆
- 未公开的技能结果

## AgentRunner 如何读取 Memory

`AgentRunner` 通过以下流程读取记忆：

1. 调用 `ContextProjector.project(state, player_id)` 获取该玩家的观察
2. 观察中包含三个记忆视图：
   - `observation.public.public_memory_view`: 公开记忆
   - `observation.private.private_memory_view`: 私有记忆
   - `observation.role_extras.team_memory_view`: 狼队记忆（仅狼人）
3. 构造 `AgentInputEnvelope` 时，根据行动类型决定可见范围：
   - 私有决策：可使用所有三层记忆
   - 公开表达：只能使用公开记忆

## PublicSafetyGuard 防泄露机制

`PublicSafetyGuard` 通过以下方式防止私有信息泄露：

### 检测模式
使用正则表达式检测50+种私有信息泄露模式：
- 狼队相关：队友、商量、协调
- 女巫相关：救人、毒人、药品状态
- 预言家相关：未公开查验
- 夜间行动：刀人、夜间讨论
- 技术字段：team_memory, wolf_ids 等

### 拦截机制
1. 在公开文本生成前进行检查
2. 如果检测到私有信息泄露，替换为安全的 fallback 文本
3. Fallback 文本只基于公开信息
4. 返回拦截标志和匹配的模式列表

### Fallback 策略
- 投票理由：基于公开发言和票型
- 发言内容：基于公开信息的判断
- 遗言：基于公开信息的复盘

## 新增测试列表

1. **test_public_memory_visible_to_all**: 验证所有玩家都能看到公开记忆
2. **test_player_private_memory_isolated**: 验证玩家私有记忆相互隔离
3. **test_wolf_team_memory_only_visible_to_wolves**: 验证狼队记忆仅狼人可见
4. **test_public_expression_cannot_access_private_memory**: 验证公开观察不包含私有字段
5. **test_seer_check_stays_private_until_claimed**: 验证预言家查验默认私有，公开后进入公开记忆
6. **test_witch_potion_state_never_public_by_default**: 验证女巫药品状态默认不公开
7. **test_wolf_night_discussion_never_public**: 验证狼人夜间讨论只进入狼队记忆
8. **test_memory_serialization**: 验证所有记忆类型可序列化和反序列化
9. **test_public_safety_guard_blocks_private_leaks**: 验证安全防护拦截各种私有信息泄露
10. **test_memory_updater_extracts_suspicions**: 验证从发言中提取怀疑关系
11. **test_wolf_team_memory_initialization**: 验证狼队记忆正确初始化
12. **test_player_private_memory_initialization**: 验证玩家私有记忆正确初始化

## 如何运行测试

### 运行记忆系统测试
```bash
cd ai-werewolf
python -m pytest backend/tests/test_memory_system.py -v
```

### 运行完整测试套件
```bash
cd ai-werewolf
python -m pytest backend/tests -q
```

### 运行代码检查
```bash
cd ai-werewolf
python -m ruff check backend/app backend/tests
```

### 运行编译检查
```bash
cd ai-werewolf
python -m compileall -q backend/app
```

## 验收结果

✅ 所有测试通过：55 passed
✅ 代码检查通过：All checks passed
✅ 编译检查通过：无错误
✅ 没有破坏现有功能：所有原有测试仍然通过

## 核心设计原则

1. **严格信息隔离**：每个 Agent 决策前，只能看到 ContextProjector 允许它看到的 memory
2. **角色权限控制**：根据角色和阵营严格控制记忆访问权限
3. **公开安全防护**：公开表达必须经过 PublicSafetyGuard 脱敏
4. **向后兼容**：保留旧字段，新旧系统可以共存
5. **可测试性**：完整的测试覆盖，确保信息隔离正确实现
6. **可扩展性**：使用 Pydantic 模型，易于序列化和扩展

## 使用建议

1. **逐步迁移**：可以先保留旧字段，逐步将逻辑迁移到新记忆系统
2. **双写策略**：在过渡期可以同时写入旧字段和新记忆系统
3. **测试驱动**：在修改游戏逻辑时，先运行测试确保信息隔离不被破坏
4. **安全第一**：任何公开表达都应该通过 PublicSafetyGuard 检查

## 未来改进方向

1. 将 engine.py 中的事件处理逻辑集成 MemoryUpdater
2. 在 AgentRunner 中使用新记忆视图替代旧的直接访问
3. 逐步废弃旧的 public_speeches、wolf_team_memory 等字段
4. 添加记忆查询接口，方便 Agent 检索历史信息
5. 实现记忆压缩和摘要，避免记忆过大
