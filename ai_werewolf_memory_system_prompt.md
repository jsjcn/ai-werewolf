# AI Werewolf 多 Agent Memory 系统实现 Prompt

## 角色

你是一名资深 Python 后端工程师，正在维护一个工程化 **AI Werewolf 多 Agent 狼人杀项目**。

## 目标

请为当前项目实现一套清晰、可测试、可扩展的信息隔离 Memory 系统，用于支持多 Agent 狼人杀中的：

- 全局公开记忆 `PublicMemory`
- 玩家私有记忆 `PlayerPrivateMemory`
- 狼人阵营共享记忆 `WolfTeamMemory`

核心原则是：

> 不要把所有信息都放在一个全局 memory 里。狼人杀是隐藏身份博弈系统，必须严格区分公开信息、玩家私有信息和阵营共享信息。每个 Agent 决策前，只能看到 `ContextProjector` 允许它看到的 memory。

---

## 一、需要实现的三层 Memory 结构

### 1. PublicMemory：全局公开记忆

`PublicMemory` 用于保存所有玩家都能看到的信息，包括：

- 公开发言 `public_speeches`
- 公开投票 `public_votes`
- 公开死亡信息 `public_deaths`
- 公开事件 `public_events`
- 当前存活玩家 `alive_players`
- 当前死亡玩家 `dead_players`
- 白天公开讨论历史 `day_discussion_history`
- 已公开身份声明 `revealed_claims`
  - 例如某玩家跳预言家
  - 某玩家公开报查验结果
- 公开信念线索 `public_suspicion_notes`
  - 例如某玩家公开怀疑了谁
  - 怀疑理由是什么

`PublicMemory` 可以被所有玩家 Agent 看到，但只能包含公开信息。

禁止写入：

- 夜间技能结果
- 狼人队友信息
- 女巫用药私因
- 预言家未公开查验结果
- 狼队夜间讨论
- 狼队刀口共识
- 任何隐藏身份或未公开私有信息

---

### 2. PlayerPrivateMemory：每个玩家独立的私有记忆

每个玩家都应有自己的 private memory。

基础字段包括：

- `player_id`
- `role`
- `camp` / `team`
- `private_notes`
- `self_belief`
- `skill_history`
- `private_observations`
- `action_history`
- `suspicion_scores`
- `trusted_players`
- `suspected_players`
- `planned_strategy`
- `last_private_intent`

不同角色可以有不同的角色私有内容：

#### 预言家 Seer

- `seer_check_history`
  - 查验对象
  - 查验结果
  - 查验轮次
  - 是否已经公开

#### 女巫 Witch

- `witch_potion_state`
  - 解药是否使用
  - 毒药是否使用
  - 使用目标
  - 使用轮次

#### 猎人 Hunter

- `hunter_shot_state`
  - 是否可开枪
  - 是否已经开枪
  - 开枪目标

#### 狼人 Werewolf

- 个人伪装策略
- 白天发言计划
- 对好人身份的猜测
- 对神职玩家的怀疑分布

#### 平民 Villager

- 基于公开信息形成的怀疑对象
- 投票倾向
- 信任对象

`PlayerPrivateMemory` 只能被该玩家自己的私有决策通道读取，不能被其他玩家读取，也不能直接进入公开发言 prompt。

---

### 3. WolfTeamMemory：狼人阵营共享记忆

狼人比较特殊，需要有阵营共享 memory。

`WolfTeamMemory` 只能被狼人私有决策通道读取。

内容包括：

- `wolf_ids`
- `teammate_status`
- `night_discussion_history`
- `preferred_kill_target`
- `previous_kill_targets`
- `suspected_power_roles`
- `daytime_vote_plan`
- `fake_claim_plan`
- `teammate_protection_plan`
- `bussing_allowed`
- `public_suspicion_map`
- `consensus_state`

严格要求：

- `WolfTeamMemory` 不能进入任何公开发言 prompt
- 非狼人不能看到 `WolfTeamMemory`
- 狼人公开发言也不能直接引用 `WolfTeamMemory`
- 狼人公开发言必须经过 `PublicActionIsolationPolicy` 和 `PublicSafetyGuard` 脱敏
- 狼人公开理由只能基于公开信息，例如公开发言、公开投票、公开死亡和公开身份声明

---

## 二、数据结构设计

请在合适位置新增或修改 memory 数据模型。

建议新增文件：

```text
backend/app/game/memory.py
```

请使用 `Pydantic BaseModel` 或 `dataclass`，保持可序列化。

建议结构如下：

```python
from pydantic import BaseModel, Field


class PublicSpeechMemory(BaseModel):
    day: int
    phase: str
    speaker_id: int
    content: str
    referenced_players: list[int] = Field(default_factory=list)
    created_at: str | None = None


class PublicVoteMemory(BaseModel):
    day: int
    voter_id: int
    target_id: int
    reason: str | None = None


class PublicDeathMemory(BaseModel):
    day: int
    player_id: int
    public_reason: str | None = None


class PublicEventMemory(BaseModel):
    day: int
    event_type: str
    payload: dict = Field(default_factory=dict)


class RevealedClaimMemory(BaseModel):
    day: int
    player_id: int
    claim_type: str
    claim_content: str
    related_player_id: int | None = None


class PublicSuspicionNote(BaseModel):
    day: int
    source_player_id: int
    target_player_id: int
    reason: str
    score_delta: float = 0.0


class PublicMemory(BaseModel):
    speeches: list[PublicSpeechMemory] = Field(default_factory=list)
    votes: list[PublicVoteMemory] = Field(default_factory=list)
    deaths: list[PublicDeathMemory] = Field(default_factory=list)
    public_events: list[PublicEventMemory] = Field(default_factory=list)
    revealed_claims: list[RevealedClaimMemory] = Field(default_factory=list)
    suspicion_notes: list[PublicSuspicionNote] = Field(default_factory=list)
    day_discussion_history: list[str] = Field(default_factory=list)


class PlayerPrivateMemory(BaseModel):
    player_id: int
    role: str
    camp: str
    private_notes: list[str] = Field(default_factory=list)
    skill_history: list[dict] = Field(default_factory=list)
    private_observations: list[dict] = Field(default_factory=list)
    action_history: list[dict] = Field(default_factory=list)
    suspicion_scores: dict[int, float] = Field(default_factory=dict)
    trusted_players: list[int] = Field(default_factory=list)
    suspected_players: list[int] = Field(default_factory=list)
    planned_strategy: str | None = None
    last_private_intent: str | None = None
    role_specific: dict = Field(default_factory=dict)


class WolfTeamMemory(BaseModel):
    wolf_ids: list[int]
    teammate_status: dict[int, str] = Field(default_factory=dict)
    night_discussion_history: list[dict] = Field(default_factory=list)
    preferred_kill_target: int | None = None
    previous_kill_targets: list[int] = Field(default_factory=list)
    suspected_power_roles: dict[int, float] = Field(default_factory=dict)
    daytime_vote_plan: dict | None = None
    fake_claim_plan: dict | None = None
    teammate_protection_plan: dict | None = None
    bussing_allowed: bool = False
    public_suspicion_map: dict[int, float] = Field(default_factory=dict)
    consensus_state: dict | None = None
```

---

## 三、接入 GameState

请在 `GameState` 中增加：

```python
public_memory: PublicMemory
player_memories: dict[int, PlayerPrivateMemory]
wolf_team_memory: WolfTeamMemory | None
```

初始化游戏时：

1. 为每个玩家创建 `PlayerPrivateMemory`
2. 为全局创建 `PublicMemory`
3. 如果有狼人，则创建 `WolfTeamMemory`
4. 每个玩家的 private memory 只能初始化自己的：
   - `player_id`
   - `role`
   - `camp`
5. 只有狼人 private memory 和 `WolfTeamMemory` 能知道：
   - `wolf_ids`
   - `teammate_ids`

注意：

- 不要破坏原有字段
- 如果项目已有 `public_speeches`、`public_votes`、`wolf_team_memory` 等字段，可以保留旧字段，同时新增 memory 层
- 可以先做同步写入，后续再逐步迁移

---

## 四、ContextProjector 接入

请修改：

```text
ContextProjector.project(state, player_id)
```

让它根据玩家身份生成 `Observation`。

### 所有玩家可见

所有玩家都可以看到：

- `public_memory`
- 当前公开状态
- 存活玩家
- 死亡玩家
- 公开发言
- 公开投票
- 公开身份声明

### 玩家自己可见

该玩家自己可以看到：

- `player_memories[player_id]`
- 自己角色
- 自己技能历史
- 自己私有观察
- 自己策略记录

### 狼人额外可见

如果该玩家是狼人，还可以看到：

- `wolf_team_memory`
- 狼队队友信息
- 夜间讨论历史
- 团队刀口共识
- 白天投票计划

### 非狼人绝对不可见

非狼人不能看到：

- `wolf_team_memory`
- `wolf_ids`
- `teammate_ids`
- `night_discussion_history`
- `preferred_kill_target`
- `fake_claim_plan`
- `bussing_allowed`

### 公开表达通道也不可见

公开表达 prompt 中也不能看到：

- player private memory 中的 hidden role details
- `wolf_team_memory`
- `private_intent`
- private skill reason
- 未公开查验结果
- 未公开女巫用药信息

---

## 五、Memory 更新机制

请新增：

```text
backend/app/game/memory_updater.py
```

实现 `MemoryUpdater`，用于在游戏事件发生后更新 memory。

### 1. 发言事件 `SPEECH_ADDED`

发生公开发言后：

- 写入 `PublicMemory.speeches`
- 提取公开怀疑关系，写入 `PublicMemory.suspicion_notes`
- 所有玩家可以基于公开发言更新自己的 `suspicion_scores`
- 更新时不能引入任何隐藏信息

### 2. 投票事件 `VOTE_CAST`

发生公开投票后：

- 写入 `PublicMemory.votes`
- 增加 voter 对 target 的公开怀疑记录
- 可同步更新公开怀疑图

### 3. 死亡事件 `PLAYER_DIED`

发生死亡后：

- 写入 `PublicMemory.deaths`
- 只记录公开死亡信息
- 不公开具体死因，除非规则允许公开

### 4. 预言家查验

预言家查验后：

- 只写入该预言家的 `PlayerPrivateMemory.role_specific["seer_check_history"]`
- 不写入 `PublicMemory`
- 如果预言家白天公开声明查验结果，再写入 `PublicMemory.revealed_claims`

### 5. 女巫用药

女巫用药后：

- 只写入女巫自己的 `PlayerPrivateMemory.role_specific["witch_potion_state"]`
- 不写入 `PublicMemory`
- 调试 `reveal_hidden=true` 模式可以展示
- 普通模式不可展示

### 6. 狼人夜间讨论

狼人夜间讨论后：

- 写入 `WolfTeamMemory.night_discussion_history`
- 更新 `preferred_kill_target`
- 更新 `consensus_state`
- 不写入 `PublicMemory`

### 7. 狼人白天团队计划

狼队形成白天团队计划后：

- 写入 `WolfTeamMemory.daytime_vote_plan`
- 不能进入公开发言 prompt

---

## 六、Agent Runner 接入

请修改 `AgentRunner` 决策流程：

1. 调用 `ContextProjector.project(state, player_id)`
2. 得到该玩家允许看到的 `Observation`
3. 构造 `AgentInputEnvelope`
4. `AgentInputEnvelope` 中应明确区分：
   - `public_memory_view`
   - `private_memory_view`
   - `team_memory_view`
   - `action_request`
   - `allowed_actions`
   - `visibility`

### 私有决策 prompt 可以使用

- `public_memory_view`
- `private_memory_view`
- 如果是狼人，可使用 `team_memory_view`

### 公开表达 prompt 只能使用

- `public_memory_view`
- `approved_action`
- `sanitized_public_reason_seed`

### 公开表达 prompt 禁止使用

- `private_memory_view`
- `team_memory_view`
- `wolf_team_memory`
- `role_extras` 中的隐藏信息
- `private_intent`
- 未公开技能结果

---

## 七、公开安全检查

请加强 `PublicSafetyGuard` 和 `PermissionHooks`。

如果公开发言、投票理由或遗言中出现以下内容，应拦截或替换：

- “我是狼人”
- “我的狼队友”
- “我们狼队商量”
- “昨晚我们刀”
- “狼队计划”
- “队友是 P”
- “我夜里知道”
- 未公开的查验结果
- 未公开的女巫救人 / 毒人信息
- 任何只有 private memory 或 wolf team memory 才知道的信息

如果拦截，则生成 fallback 公开文本：

- 只能基于 `PublicMemory`
- 只能引用公开发言、投票、死亡和公开身份声明
- 不能暴露私有身份和夜间信息

---

## 八、测试要求

请新增或更新 pytest 测试，至少包括以下测试。

### 1. `test_public_memory_visible_to_all`

验证所有玩家都能看到 `PublicMemory` 中的公开发言和投票。

### 2. `test_player_private_memory_isolated`

验证 P1 不能读取 P2 的 private memory。

### 3. `test_wolf_team_memory_only_visible_to_wolves`

验证狼人能看到 `WolfTeamMemory`，非狼人看不到。

### 4. `test_public_expression_cannot_access_private_memory`

验证公开发言 prompt 中不包含：

- `private_memory`
- `wolf_team_memory`
- `teammate_ids`
- `preferred_kill_target`

### 5. `test_seer_check_stays_private_until_claimed`

验证预言家查验结果默认只存在于 private memory；只有公开声明后才进入 `PublicMemory.revealed_claims`。

### 6. `test_witch_potion_state_never_public_by_default`

验证女巫药品状态不会进入 `PublicMemory`。

### 7. `test_wolf_night_discussion_never_public`

验证狼人夜间讨论只写入 `WolfTeamMemory`，不进入 `PublicMemory` 和普通 Observation。

### 8. `test_memory_serialization`

验证 `PublicMemory`、`PlayerPrivateMemory`、`WolfTeamMemory` 都可以 JSON 序列化和反序列化。

---

## 九、不要做的事情

请不要做以下事情：

- 不要把所有玩家的完整状态直接塞进 prompt
- 不要让公开表达 prompt 读取 private memory
- 不要让非狼人看到 `WolfTeamMemory`
- 不要在 `PublicMemory` 中存储未公开技能结果
- 不要在一局游戏过程中直接修改角色策略 YAML
- 不要破坏现有 `GameState`、`AgentTrace`、`Agent I/O Contract` 的基本结构
- 不要删除已有字段，除非测试全部通过并能兼容旧逻辑

---

## 十、验收标准

实现完成后请确保以下命令通过：

```bash
python -m pytest backend/tests -q
python -m ruff check backend/app backend/tests
python -m compileall -q backend/app
```

---

## 十一、最终输出要求

完成后请输出：

1. 修改了哪些文件
2. 新增了哪些 memory 数据结构
3. `ContextProjector` 如何做信息隔离
4. `AgentRunner` 如何读取 memory
5. `PublicSafetyGuard` 如何防止泄露
6. 新增测试列表
7. 如何运行测试

---
