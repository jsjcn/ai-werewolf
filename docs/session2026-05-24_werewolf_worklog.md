# 2026-05-24 AI Werewolf Agent 框架与狼人协同改造工作记录

本文档记录 2026-05-24 会话中围绕 AI Werewolf 项目完成的架构梳理、技术图绘制、狼人 Agent 协同策略设计、代码改造、测试验证和前后端重启情况。

## 1. 用户需求

本次会话中用户提出了三个主要要求：

1. 参考根目录 `ARCHITECTURE.md`，为 `ai-werewolf` 项目画一张系统架构图，尤其突出 Agent 框架。
2. 分析狼人 Agent 投票时总是投队友的问题，设计一种让狼人与狼之间协同合作的技术方案，考虑是否引入共享 memory。
3. 直接修改代码，让狼人投票不再随机伤害狼队利益，而是基于狼队协同、共享记忆和局势判断行动。
4. 修改后重新启动前后端，并将本次修改记录到 5.24 worklog。

## 2. Agent 架构图整理

新增文档：

- `docs/agent_framework_architecture.md`

该文档基于 `ARCHITECTURE.md` 和实际代码实现整理，主要包含三张 Mermaid 图：

1. **Overall System Architecture**
   - 展示 Frontend、FastAPI、WerewolfEngine、AgentRunner、LLM、Evolution、Storage 等模块之间的关系。

2. **Agent Decision Harness**
   - 展示 `AgentRunner.decide()` 的完整决策链路：
     - `PlayerAgentRegistry.ensure()`
     - `ContextProjector.project()`
     - `DiscussionFormatter`
     - `PromptBuilder`
     - `HeuristicRoleAgent`
     - `DeepSeekClient`
     - `SchemaValidator`
     - `PermissionHooks`
     - `RepairLoop`
     - `AgentTrace`

3. **Runtime Sequence**
   - 展示前端调用 `/api/games/{game_id}/step` 后，后端如何推进 `WerewolfEngine.step()`，并调用 Agent 生成动作、校验动作、写入状态和返回 snapshot。

## 3. 狼人投票问题分析

用户指出：狼人可以投队友，例如为了掩护自己、卖队友做身份，但不能总是无脑投队友。投票局势应该服务于狼方胜利。

现有代码中的问题主要在于：

1. `RuleExecutor` 只判断动作是否合法，不判断动作是否有阵营收益。
2. 投队友在白天投票阶段是合法动作，因此不会被规则层拒绝。
3. `HeuristicRoleAgent._vote()` 原本会尽量排除队友，但 LLM 模式下如果模型输出投队友，只要 schema 和规则合法，就可能被采纳。
4. 系统已有 `wolf_team_private_chat`，但它只是夜间私聊记录，还不是可指导白天投票的狼队共享记忆。

因此本次改造目标是：保留“卖队友”这种高级策略，但必须经过团队收益判断。默认情况下狼人应协同攻击好人目标，只有队友已经不可救、卖队友能帮助存活狼人做身份时，才允许投队友。

## 4. 技术方案：WolfTeamMemory + WolfCoordinator

本次采用的方案是新增：

1. `WolfTeamMemory`
   - 狼队共享记忆。
   - 记录狼队队友、公共怀疑分、疑似神职、当前票型、掩护策略和最近投票计划。

2. `WolfVotePlan`
   - 狼队投票计划。
   - 包含：
     - `primary_target`：狼队优先推动目标。
     - `backup_target`：备选目标。
     - `avoid_targets`：默认不应投票的狼队友。
     - `bus_allowed`：是否允许卖队友。
     - `bus_target`：允许卖的队友。
     - `bus_reason`：允许卖队友的原因。

3. `WolfCoordinator`
   - 狼队协同规划器。
   - 每次狼人行动前更新共享 memory。
   - 在狼人投票前生成 `wolf_vote_plan`。
   - 对 LLM 输出的投队友行为做团队策略检查。

核心原则：

```text
狼人投队友不是禁止项，而是受控策略项。
只有 bus_allowed=true 且投票目标等于 bus_target 时，投队友才被认为合理。
否则，投队友会被视为不符合狼队计划，并触发 fallback。
```

## 5. 后端代码改造

### 5.1 新增狼队共享记忆模块

新增文件：

- `backend/app/harness/wolf_memory.py`

主要类：

- `WolfTeamMemory`
- `WolfVotePlan`
- `WolfCoordinator`

关键能力：

1. `update_memory()`
   - 根据 `GameState` 和 `SocialBeliefGraph` 更新狼队共享记忆。
   - 记录队友、公共怀疑分、票型、疑似神职和掩护提示。

2. `build_vote_plan()`
   - 根据当前局势计算狼人团队投票计划。
   - 优先选择对狼方收益高的非狼人目标。
   - 当队友压力过高且不可救时，允许 `bus_allowed=true`。

3. `teammate_vote_policy_reason()`
   - 检查某个狼人投队友是否被当前 `wolf_vote_plan` 授权。
   - 未授权投队友时返回拒绝原因，供 `AgentRunner` 触发 fallback。

### 5.2 GameState 增加狼队共享记忆

修改文件：

- `backend/app/game/state.py`

新增字段：

```python
wolf_team_memory: dict = Field(default_factory=dict)
```

该字段用于在单局游戏状态中保存狼队共享记忆，便于后续步骤、回放和前端调试查看。

### 5.3 ContextProjector 暴露狼人私有协同信息

修改文件：

- `backend/app/game/context_projector.py`

改造内容：

1. `RoleExtraObservation` 新增：
   - `wolf_team_memory`
   - `wolf_vote_plan`

2. 当观察者是狼人时，`ContextProjector.project()` 会把：
   - 狼队友列表
   - 狼队私聊
   - 狼队共享 memory
   - 最近投票计划

   注入到 `role_extras`。

3. `serialize_for_frontend()` 在 `reveal_hidden=True` 时返回：

```python
"wolf_team_memory": dict(state.wolf_team_memory)
```

这便于前端调试和观察狼人团队策略。

### 5.4 AgentRunner 接入 WolfCoordinator

修改文件：

- `backend/app/harness/agent_runner.py`

改造内容：

1. 初始化时新增：

```python
self.wolf_coordinator = WolfCoordinator()
```

2. 在 `decide()` 中，如果当前玩家是狼人，则先调用：

```python
team_context = self.wolf_coordinator.prepare_for_wolf(...)
```

3. 将 `team_context` 合并进 `effective_strategy`，使后续：
   - 启发式 Agent
   - LLM prompt
   - RepairLoop fallback

   都能看到狼队共享 memory 和投票计划。

4. LLM 输出后新增团队策略检查：

```python
team_policy_reason = self.wolf_coordinator.teammate_vote_policy_reason(...)
```

如果 LLM 未经授权投队友，则调用：

```python
self.heuristic.fallback(...)
```

生成符合团队计划的替代动作。

### 5.5 HeuristicRoleAgent 使用共享投票计划

修改文件：

- `backend/app/harness/role_agents.py`

改造内容：

1. 新增 `_wolf_vote_target()`。
2. 狼人投票时优先读取 `wolf_vote_plan`：
   - 如果允许卖队友，则投 `bus_target`。
   - 否则优先投 `primary_target`。
   - 主目标不可用时投 `backup_target`。
   - 未命中计划时，才回到原有怀疑图逻辑。

3. 普通情况下，狼人仍会排除队友，避免把队友作为默认投票目标。

## 6. 新增测试

新增文件：

- `backend/tests/test_wolf_coordination.py`

测试覆盖三个核心场景：

1. `test_wolf_vote_plan_prefers_enemy_over_saveable_teammate`
   - 即使某个狼队友怀疑分很高，只要仍可救，狼队计划应优先推动好人目标。

2. `test_wolf_policy_rejects_llm_teammate_vote_without_bus_plan`
   - 模拟 LLM 输出投队友。
   - 如果当前计划没有授权卖队友，则 `WolfCoordinator` 拦截该动作并触发 fallback。

3. `test_wolf_vote_plan_allows_bus_when_teammate_is_unsavable`
   - 当队友票型压力过大且不可救时，允许 `bus_allowed=true`。
   - 此时狼人可以投队友，用于掩护存活狼人。

## 7. 验证结果

已通过的验证：

```powershell
pytest backend/tests/test_wolf_coordination.py backend/tests/test_agent_schema.py
```

结果：

```text
5 passed
```

```powershell
pytest backend/tests/test_engine_flow.py backend/tests/test_api_websocket.py backend/tests/test_replay.py
```

结果：

```text
5 passed
```

```powershell
python -m ruff check backend/app/harness/wolf_memory.py backend/app/harness/agent_runner.py backend/app/harness/role_agents.py backend/app/game/state.py backend/app/game/context_projector.py backend/tests/test_wolf_coordination.py
```

结果：

```text
All checks passed
```

完整后端测试：

```powershell
pytest backend/tests
```

结果：

```text
25 passed, 2 failed
```

失败项：

- `backend/tests/test_information_isolation.py::test_hunter_cannot_see_wolves`
- `backend/tests/test_role_actions.py::test_hunter_shot_legality`

失败原因：

默认 6 人局角色配置中没有猎人，但旧测试直接查找 `Role.HUNTER`，因此抛出 `StopIteration`。该问题与本次狼队共享 memory 和协同投票改造无关，本次没有顺手修改旧测试。

## 8. 前后端重启与运行状态

用户要求重新启动前后端。

处理结果：

1. 后端健康检查通过：

```text
http://127.0.0.1:8000/api/health
```

返回：

```json
{"status":"ok","service":"ai-werewolf"}
```

2. 前端已启动：

```text
http://127.0.0.1:5173
```

3. 前端日志路径：

```text
D:\code\大作业\媒体计算\pFedMMA\ai-werewolf\.codex_logs\frontend.log
```

4. 后端已确认加载到新代码：
   - 创建游戏接口返回中已包含 `wolf_team_memory` 字段。

注意事项：

Windows 网络查询仍报告 8000 端口由旧 PID `53264` 监听，但该 PID 已不可枚举。后端服务本身正常响应，并已加载本次新增的 `wolf_team_memory` 字段。

## 9. 本次改造后的效果

本次改造后，狼人投票行为变为：

1. 默认协同攻击好人目标。
2. 狼人共享当前票型、公共怀疑分、疑似神职和团队计划。
3. LLM 不能随意投队友；未经 `wolf_vote_plan` 授权的投队友动作会被拦截。
4. 在队友不可救时，系统允许“卖队友”策略，帮助其他狼人做身份。
5. 狼队策略从单个 Agent 的局部判断，升级为“共享记忆 + 团队计划 + 策略检查”的协同决策。

## 10. 后续可扩展方向

后续还可以继续增强：

1. 将 `WolfTeamMemory` 持久化到数据库，用于跨局学习。
2. 给 `WolfCoordinator` 增加更明确的胜率估计函数。
3. 在前端调试面板展示 `wolf_vote_plan`，便于观察狼人协同逻辑。
4. 让狼队夜间交流不只是记录结果，而是先生成共同战术，再影响白天发言和投票。
5. 将好人阵营也扩展为类似的“阵营公共推理状态”，但需要严格避免信息泄露。

## 11. 追加记录：后续 Agent 工程化与信息隔离改造

> 本节记录在上方工作之后继续完成的改造。早先记录中的部分测试失败已在后续修复，最终验证结果见 11.8。

### 11.1 wolfcha 技术框架分析与对比文档

- 新增文档：`docs/wolfcha_technical_framework_and_comparison.md`。
- 梳理了 GitHub 项目 `wolfcha` 的整体技术框架、模块边界、Agent 组织方式、对局驱动方式和可借鉴的工程思路。
- 对比了 `wolfcha` 与本项目 `ai-werewolf` 的差异：
  - `wolfcha` 更偏向已有狼人杀 Agent 项目的架构参考。
  - `ai-werewolf` 当前更偏向可视化、可调度、可验证的多 Agent 对局系统。
- 总结了可借鉴方向：
  - 更清晰的角色 Agent 分工。
  - 狼队协作记忆。
  - 对话流程与夜间行动的事件化。
  - 可观察、可回放、可测试的 Agent 行为链路。

### 11.2 双层角色扮演 Agent

完成了“双层角色扮演 Agent”设计与落地，不再是简单 demo。

- 新增 `backend/app/harness/persona.py`：
  - 定义 12 个有辨识度的虚拟玩家人设。
  - 每个玩家包含外显说话风格、内在人格动机、推理习惯、伪装倾向和压力反应。
  - 将“玩家人格层”和“游戏身份策略层”分离，避免角色身份直接吞掉人物性格。
- 修改 `backend/app/harness/player_agent.py`：
  - Agent profile 绑定 persona 与 private mind。
  - 为策略层、公开表达层、私有推理层提供基础信息。
- 修改 `backend/app/harness/prompt_builder.py`：
  - Prompt 中加入双层角色扮演契约。
  - 要求模型同时遵守“稳定人物形象”和“当前游戏身份目标”。
- 修改 `backend/app/harness/role_agents.py`：
  - 启发式发言也会使用人设语气，避免无模型路径退化成模板话术。
- 修改前端：
  - `frontend/src/components/InteractionProcessPanel.tsx`
  - `frontend/src/styles.css`
  - 增加玩家人设信息展示。
- 新增测试：
  - `backend/tests/test_two_layer_roleplay.py`
- 修复早先猎人相关测试的局数问题：
  - `backend/tests/test_information_isolation.py`
  - `backend/tests/test_role_actions.py`
  - 将需要猎人的场景调整到 9 人局。

### 11.3 企业级信息隔离：Policy-as-Code 公私通道隔离

针对“狼人公开发言 / 投票理由底层已经泄露”的问题，做了根因级修复，而不是只替换文案。

采用的技术路线：

- Policy-as-Code
- PEP / PDP 风格的策略执行点与策略决策点
- 公私双通道 Agent 执行模型
- 公开表达只允许访问脱敏后的 public envelope

核心改造：

- 新增 `backend/app/harness/isolation_policy.py`：
  - 实现 `PublicActionIsolationPolicy`。
  - 私有决策可以使用身份、狼队记忆、夜间讨论等私有上下文。
  - 公开表达只能使用公开观察、已脱密事实和批准后的动作。
- 修改 `backend/app/harness/agent_runner.py`：
  - `speech`、`vote`、`last_words` 等公开动作走 public expression channel。
  - 公开 prompt 不再携带 `wolf_team_memory`、`wolf_vote_plan`、`teammate_ids`、`private_mind` 等私有字段。
  - 公开表达不能修改已经批准的目标，只能解释或表述。
- 修改 `backend/app/harness/prompt_builder.py`：
  - 新增 public message 构造路径。
  - 公开表达 prompt 与私有决策 prompt 分离。
- 修改 `backend/app/game/public_safety.py`：
  - 新增公开安全检查与发言压缩能力。
  - 对暴露身份、暴露狼队协作、暴露私有策略的内容进行拦截或改写。
- 修改 `backend/app/harness/permission_hooks.py`：
  - 增加公开字段安全检查。
- 修改 `backend/app/game/context_projector.py`：
  - `reveal_hidden=false` 时剥离 `payload`、`private_payload`、夜间私有 actor / target、agent traces 和 `private_mind`。
  - `reveal_hidden=true` 时保留调试信息，便于开发验证。

新增验证：

- `backend/tests/test_public_safety.py`
- `backend/tests/test_wolf_coordination.py` 中新增公开投票 prompt 隔离测试：
  - 验证公开投票 prompt 不包含 `wolf_team_memory`、`wolf_vote_plan`、`teammate_ids`、`private_mind` 等私有上下文。

### 11.4 狼人夜间多轮讨论与共识同步

修复了“狼人第一轮已经统一刀口，但第二轮无视上一轮选择”的逻辑问题。

- 修改 `backend/app/game/state.py`：
  - 增加 `max_wolf_discussion_rounds = 4`。
- 重构 `backend/app/game/engine.py`：
  - 新增 `_wolf_night_discussion_until_consensus`。
  - 新增 `_publish_wolf_discussion_state`。
  - 新增 `_normalize_wolf_kill_action`。
  - 新增 `_target_from_wolf_speech`。
  - 狼人夜聊支持多轮讨论，直到意见一致或达到安全上限。
  - 每一轮讨论后的 `preferred_target` 会进入下一轮 prompt。
  - 如果自然语言中已经表达“统一刀口为 Pn”，但 JSON target 不一致，会按可验证文本进行归一化。
- 修改 `backend/app/harness/role_agents.py`：
  - 狼人夜间 kill 行动会读取 `wolf_night_discussion.preferred_target`。
  - 启发式路径也会尊重已形成的狼队共识。
- 修改 `backend/app/harness/wolf_memory.py`：
  - 增加 `night_discussion`。
  - 对 prompt 暴露 `wolf_night_discussion`，确保下一轮能够同步上一轮讨论结论。

新增或扩展测试：

- `test_wolf_night_discussion_preferred_target_is_used_next_round`
- `test_wolf_chat_speech_target_normalizes_json_target`
- 狼队协作相关测试覆盖多轮夜聊和共识归一化。

### 11.5 夜间技能理由、夜死遗言与前端播放修复

修复了预言家 / 女巫夜间理由不显示、夜晚死亡遗言时序错误、遗言气泡不清空等问题。

- 修改 `backend/app/game/engine.py`：
  - 夜间死亡不再在 `NIGHT_RESOLUTION` 立刻触发遗言。
  - 新增 `_start_day_announcement()`。
  - 新增 `_trigger_announced_night_death_followups()`。
  - 现在先公布昨夜信息，再触发夜死玩家遗言。
  - 白天放逐、猎人开枪等即时死亡仍保持即时遗言。
  - 新增 `_has_last_words_spoken` 防止重复遗言。
- 修改 `frontend/src/components/WerewolfReplayHighlights.tsx`：
  - 区分狼人密谈中的 `initiator`、`responder`、`system`、`consensus`。
  - 预言家和女巫夜间行动读取并展示 `private_reason`。
  - 遗言帧之后清空 last_words 气泡，使后续对话框重新渲染为空。

新增测试：

- `backend/tests/test_engine_flow.py`
  - 新增 `test_night_death_last_words_wait_until_day_announcement`。
- `test_reveal_hidden_preserves_night_action_private_reasons`
  - 验证 debug / reveal 模式下夜间行动理由仍可用于前端展示。

### 11.6 对局流程拆分与卡顿优化

修复了游戏开始时“六个 agent 已就绪”卡很久，以及第一天“正在判断胜负”卡顿的问题。

- 重构 `WerewolfEngine.step()`：
  - 由“一次 step 跑完整个夜晚”改为细粒度阶段推进。
  - 新阶段包括：
    - `SETUP`
    - `NIGHT_START`
    - `WEREWOLF_KILL`
    - `SEER_CHECK`
    - `WITCH_ACTION`
    - `NIGHT_RESOLUTION`
  - 前端可以持续收到阶段性事件，不会长时间停在单个状态。
- 修改 `frontend/src/stores/gameStore.ts`：
  - `LIVE_STEP_DELAY_MS` 从 800ms 调整到 260ms。
  - 移除启动后的首次额外等待。

### 11.7 正式 Agent I/O Contract 层

根据“输入输出要结构化，让多 Agent 系统从自然语言聊天变成可调度、可验证、可执行的工程系统”的要求，新增正式 Agent I/O Contract 层。

新增 `backend/app/harness/contracts.py`，核心结构包括：

- `AgentInputEnvelope`
  - Agent 输入信封。
  - 明确 actor、action_type、phase、public_observation、private_context_ref、allowed_targets、policy_scope 等字段。
- `ActionRequest`
  - 结构化动作请求。
- `AgentDecisionEnvelope`
  - Agent 决策信封。
  - 包含 action_request、private_intent、public_plan、executable_command、policy_checks、raw_response_ref。
- `PrivateIntent`
  - 私有意图层，用于记录不可公开的策略、证据和身份相关推理。
- `PublicUtterancePlan`
  - 公开表达计划，只允许放置可公开的表达依据。
- `ExecutableCommand`
  - 可执行命令层，供游戏引擎消费。
- `EvidenceRef`
  - 证据引用，避免自然语言散落。
- `PolicyCheckResult`
  - 策略检查结果。
- 策略辅助函数：
  - `legality_policy_check`
  - `public_isolation_policy_check`
  - `teammate_vote_policy_check`

配套修改：

- 修改 `backend/app/game/state.py`：
  - `AgentTrace` 增加 `input_contract` 和 `decision_contract`。
- 修改 `backend/app/harness/agent_runner.py`：
  - 每次 Agent 决策都会构造 `AgentInputEnvelope`。
  - LLM / 启发式输出会被包装成 `AgentDecisionEnvelope`。
  - 最终动作从 `ExecutableCommand` 落到游戏引擎。
  - trace 与玩家 `action_history` 都会保存 contract。
- 修改 `backend/app/harness/prompt_builder.py`：
  - prompt 中加入 `agent_input_contract`。
  - public expression prompt 加入公开表达 contract。
- 修改 `backend/app/game/context_projector.py`：
  - debug / reveal 模式下可以查看 input / decision contract，便于定位 Agent 行为链路。

新增测试：

- `backend/tests/test_agent_io_contract.py`
  - 验证 trace 记录 input / decision contract。
  - 验证 executable command 与最终 action 一致。
  - 验证 public expression contract 不包含狼人私有上下文。
  - 验证玩家 `action_history` 包含 `decision_contract`。

### 11.8 最终验证结果

后续改造完成后执行了完整验证：

- `python -m pytest backend/tests -q`
  - 结果：`43 passed`
- `python -m ruff check backend/app backend/tests`
  - 结果：`All checks passed`
- `python -m compileall -q backend/app`
  - 结果：通过
- `npm run build`
  - 结果：通过

最终状态：

- 早先 worklog 中记录的 `25 passed, 2 failed` 已被后续修复覆盖。
- 后端健康检查通过：`http://127.0.0.1:8000/api/health`。
- 前端开发服务可访问：`http://127.0.0.1:5173/`。
