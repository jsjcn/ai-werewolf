# AI Werewolf 项目架构文档

## 项目概述

AI Werewolf 是一个工程化多智能体隐藏身份游戏系统，实现了完整的狼人杀规则引擎、LLM 驱动的角色智能体、结构化 Agent I/O Contract、严格信息隔离、可视化回放前端和自进化策略系统。

**核心特性：**
- 确定性规则引擎，支持 6 人和 9 人模式
- 正式 Agent I/O Contract 层，将输入、决策、公开表达和可执行命令结构化
- Policy-as-Code 公私通道隔离，公开发言/投票理由不能接触狼人私有上下文
- 双层角色扮演 Agent：虚拟玩家人格层 + 狼人杀身份策略层
- 狼队共享记忆与夜间多轮讨论，直到达成刀口共识或达到安全上限
- 严格的信息隔离机制（ContextProjector + IsolationPolicy + PublicSafetyGuard）
- 基于事件溯源的完整回放系统
- 自进化策略版本管理（锦标赛、A/B 测试、自动晋升/回滚）
- 人机混合对局支持
- 实时 WebSocket 推送
- 完整的评估报告和排行榜系统

---

## 技术栈

### 后端 (Backend)

**核心框架：**
- **Python 3.11+**
- **FastAPI 0.136+** - 异步 Web 框架
- **Uvicorn** - ASGI 服务器
- **Pydantic 2.10+** - 数据验证和序列化
- **SQLAlchemy 2.0+** - ORM 和数据库抽象层
- **SQLite** - 默认持久化数据库

**开发工具：**
- **pytest 8.3+** - 单元测试框架
- **ruff 0.15+** - 代码检查和格式化
- **mypy 1.14+** - 静态类型检查

**LLM 集成：**
- `DeepSeekClient` 封装 OpenAI 兼容 Chat Completions 接口
- 默认目标模型为小米 MiMo-V2.5-Pro（`mimo-v2.5-pro`）
- `AGENT_USE_LLM=false` 或无 API Key 时自动走 Mock / 启发式路径

### 前端 (Frontend)

**核心框架：**
- **React 19.0** - UI 框架
- **TypeScript 5.7** - 类型安全
- **Vite 6.0** - 构建工具和开发服务器

**状态管理与可视化：**
- **Zustand 5.0** - 轻量级状态管理
- **D3.js 7.9** - 数据可视化（信念图、投票图）
- **Lucide React 0.468** - 图标库

**样式：**
- 原生 CSS（`styles.css`）
- 响应式布局

### 部署与容器化

- **Docker Compose** - 多容器编排
- **Redis 7** - 缓存和会话存储（可选）
- **Makefile** - 自动化构建和部署脚本

---

## 系统架构

### 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend (React)                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ GameRoom │  │  Replay  │  │Evolution │  │Leaderboard│   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│         │              │              │              │       │
│         └──────────────┴──────────────┴──────────────┘       │
│                        │ WebSocket / REST API                │
└────────────────────────┼─────────────────────────────────────┘
                         │
┌────────────────────────┼─────────────────────────────────────┐
│                   Backend (FastAPI)                          │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              API Layer (FastAPI Routers)             │   │
│  │  /api/games  /api/evolution  /api/leaderboard       │   │
│  └──────────────────────────────────────────────────────┘   │
│                         │                                     │
│  ┌──────────────────────┴─────────────────────────────┐     │
│  │            Game Engine (WerewolfEngine)            │     │
│  │  ┌─────────────┐  ┌─────────────┐  ┌────────────┐ │     │
│  │  │ Rule Engine │  │Phase Manager│  │Win Checker │ │     │
│  │  └─────────────┘  └─────────────┘  └────────────┘ │     │
│  └────────────────────────────────────────────────────┘     │
│                         │                                     │
│  ┌──────────────────────┴─────────────────────────────┐     │
│  │          Agent Harness (AgentRunner)               │     │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────┐ │     │
│  │  │Context       │  │Agent I/O     │  │Prompt    │ │     │
│  │  │Projector     │  │Contracts     │  │Builder   │ │     │
│  │  └──────────────┘  └──────────────┘  └──────────┘ │     │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────┐ │     │
│  │  │Isolation     │  │Schema/Repair │  │Heuristic │ │     │
│  │  │Policy        │  │Loop          │  │Fallback  │ │     │
│  │  └──────────────┘  └──────────────┘  └──────────┘ │     │
│  │  ┌──────────────┐  ┌──────────────┐               │     │
│  │  │Persona       │  │Wolf Team     │               │     │
│  │  │Profiles      │  │Memory        │               │     │
│  │  └──────────────┘  └──────────────┘               │     │
│  └────────────────────────────────────────────────────┘     │
│                         │                                     │
│  ┌──────────────────────┴─────────────────────────────┐     │
│  │         LLM Client (OpenAI-compatible)             │     │
│  │  ┌──────────────┐           ┌──────────────┐      │     │
│  │  │ MiMo API     │    OR     │ Mock Client  │      │     │
│  │  │ (OpenAI fmt) │           │ + Heuristic  │      │     │
│  │  └──────────────┘           └──────────────┘      │     │
│  └────────────────────────────────────────────────────┘     │
│                         │                                     │
│  ┌──────────────────────┴─────────────────────────────┐     │
│  │      Evolution & Evaluation System                 │     │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────┐ │     │
│  │  │Tournament    │  │Version       │  │BadCase   │ │     │
│  │  │Runner        │  │Manager       │  │Miner     │ │     │
│  │  └──────────────┘  └──────────────┘  └──────────┘ │     │
│  │  ┌──────────────┐  ┌──────────────┐               │     │
│  │  │A/B Test      │  │Self Evaluator│               │     │
│  │  └──────────────┘  └──────────────┘               │     │
│  └────────────────────────────────────────────────────┘     │
│                         │                                     │
│  ┌──────────────────────┴─────────────────────────────┐     │
│  │         Storage Layer (SQLAlchemy + SQLite)        │     │
│  │  Games | Players | Events | Traces | Strategies   │     │
│  └────────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────────┘
```

---

## 核心模块详解

### 1. Game Engine (游戏引擎)

**位置：** `backend/app/game/`

**核心组件：**

#### WerewolfEngine (`engine.py`)
- **职责：** 游戏流程控制器，管理夜晚/白天循环
- **关键方法：**
  - `setup_game()` - 初始化游戏，分配角色
  - `run_full_game()` - 自动运行完整游戏
  - `step()` - 单步推进一个可观察阶段，用于前端逐步播放和 WebSocket 推送
  - `run_night()` - 兼容批处理夜晚流程，内部仍拆分为细粒度阶段
  - `_start_night()` - 进入夜晚并发布阶段事件
  - `_run_werewolf_kill_phase()` - 狼人夜间密谈、共识归一化和刀人
  - `_run_seer_check_phase()` - 预言家查验并记录私有理由
  - `_run_witch_action_phase()` - 女巫救/毒并记录私有理由
  - `_resolve_night_phase()` - 结算夜晚死亡，但不立即触发夜死遗言
  - `_start_day_announcement()` - 公布昨夜信息后再触发夜死玩家遗言
  - `_wolf_night_discussion_until_consensus()` - 狼人多轮讨论直到达成刀口共识
  - `_trigger_last_words()` - 触发出局玩家遗言

#### GameState (`state.py`)
- **职责：** 游戏状态容器，包含所有可序列化的游戏数据
- **核心字段：**
  - `players: list[PlayerState]` - 玩家列表
  - `events: list[GameEvent]` - 事件日志（事件溯源）
  - `traces: list[AgentTrace]` - 智能体决策轨迹，包含 input / decision contract
  - `public_speeches` / `public_votes` - 公开发言和投票记录
  - `wolf_team_memory: dict` - 狼队共享记忆、白天票型计划和夜间讨论状态
  - `belief: dict` - 社交信念图快照
  - `phase: Phase` - 当前阶段
  - `day: int` - 当前天数
  - `config.max_wolf_discussion_rounds` - 狼人夜间密谈最大轮数

#### RuleExecutor (`rules.py`)
- **职责：** 规则验证器，确保所有动作合法
- **关键方法：**
  - `allowed_actions_for_player()` - 返回玩家当前可执行的动作
  - `validate_action()` - 验证动作合法性
  - `public_player_payload()` - 生成公开玩家信息

#### Phase & EventType (`phases.py`, `events.py`)
- **Phase：** 游戏阶段枚举（NIGHT_START, WEREWOLF_KILL, SPEECH, VOTE, LAST_WORDS 等）
- **EventType：** 事件类型枚举（PLAYER_DIED, SPEECH_ADDED, VOTE_CAST, LAST_WORDS_SPOKEN 等）

#### ContextProjector (`context_projector.py`)
- **职责：** 信息隔离核心，为每个玩家生成受限观察
- **关键方法：**
  - `project(state, player_id)` - 生成 `Observation` 对象
  - `serialize_for_frontend()` - 序列化为前端格式
- **Observation 结构：**
  - `public` - 所有玩家可见（存活状态、公开发言、投票）
  - `private` - 仅自己可见（自己的角色、技能状态、私密结果）
  - `role_extras` - 角色特定信息（狼人队友、预言家查验历史、女巫药品状态）
- **前端投影规则：**
  - `reveal_hidden=false` 时剥离私有 payload、夜间私有 actor / target、agent traces 和 private mind
  - `reveal_hidden=true` 时保留调试字段，包括夜间技能理由、input contract 和 decision contract

#### PublicSafetyGuard (`public_safety.py`)
- **职责：** 公开文本最后一道安全闸，防止私有策略进入公开发言、投票理由和遗言
- **能力：**
  - 检测狼队协作、私有决策、未公开夜间信息等泄露模式
  - 对危险公开文本生成只基于公开信息的 fallback
  - `compress_public_speech()` 在字数超限时按句子/分句压缩，避免硬截断导致逻辑断裂

---

### 2. Agent Harness (智能体框架)

**位置：** `backend/app/harness/`

#### AgentRunner (`agent_runner.py`)
- **职责：** 智能体决策协调器
- **流程：**
  1. 调用 `ContextProjector` 生成玩家专属 `Observation`
  2. 构造 `AgentInputEnvelope`，明确 action request、可见性、公开观察和私有上下文
  3. 调用 `PromptBuilder` 构建私有决策 prompt
  4. 调用 `DeepSeekClient` 或 `HeuristicRoleAgent` 生成候选动作
  5. 调用 `SchemaValidator`、`RuleExecutor`、`RepairLoop` 完成结构校验和合法性修复
  6. 对 `speech` / `vote` / `last_words` 触发 `PublicActionIsolationPolicy`，用公开表达通道重新生成可公开话术
  7. 调用 `PublicSafetyGuard` 和 `PermissionHooks` 进行最后文本安全检查
  8. 构造 `AgentDecisionEnvelope`，将最终动作、私有意图、公开表达和可执行命令写入 `AgentTrace`

#### Agent I/O Contract (`contracts.py`)
- **职责：** 将多 Agent 系统从自然语言聊天升级为可调度、可验证、可执行的工程管道
- **核心结构：**
  - `AgentInputEnvelope` - Agent 输入信封，包含玩家、阶段、请求动作、公开观察、私有观察、策略上下文和 policy context
  - `ActionRequest` - 当前需要完成的动作、阶段、合法动作列表和是否需要公开表达
  - `AgentDecisionEnvelope` - Agent 决策信封，包含私有意图、公开表达计划、可执行命令和策略检查结果
  - `PrivateIntent` - 私有推理与阵营策略摘要，只进入 trace / debug，不进入公开 prompt
  - `PublicUtterancePlan` - 公开表达计划，只能引用公开证据和脱密事实
  - `ExecutableCommand` - 游戏引擎真正消费的动作命令
  - `PolicyCheckResult` - 合法性、公私隔离、狼队投票约束等策略检查记录
- **落点：**
  - `AgentTrace.input_contract`
  - `AgentTrace.decision_contract`
  - `PlayerState.action_history[].decision_contract`

#### PromptBuilder (`prompt_builder.py`)
- **职责：** 构建 LLM 提示词
- **输入：** `Observation` + `preferred_action` + `strategy` + `AgentInputEnvelope`
- **输出：** `[{role: "system", content: ...}, {role: "user", content: ...}]`
- **Prompt 来源：**
  - 角色、阶段和输出 schema
  - `backend/app/strategy/default_strategies/*.yaml`
  - 双层角色扮演 profile
  - Agent I/O Contract
- **公开表达专用路径：**
  - `build_public_messages()` 只接收 `PUBLIC_EXPRESSION` envelope
  - 公开 prompt 不包含 `wolf_team_memory`、`wolf_vote_plan`、`teammate_ids`、`private_mind` 等私有字段

#### PublicActionIsolationPolicy (`isolation_policy.py`)
- **职责：** 以 Policy-as-Code 方式隔离私有决策和公开表达
- **规则：**
  - 私有决策通道可以看到自己的身份、技能状态、狼队记忆和夜间讨论
  - 公开表达通道只能看到公开局势、已批准动作和脱密事实
  - 公开响应不能修改已经批准的投票目标或 action type
  - 预言家、女巫、猎人等角色只会脱密自己可以公开宣称的事实

#### Persona / PlayerAgent (`persona.py`, `player_agent.py`)
- **职责：** 双层角色扮演 Agent
- **第一层：虚拟玩家人格**
  - 姓名、昵称、职业、公开形象、口头禅、说话风格、桌面习惯
  - 内在人格、压力反应、推理偏好、信任/冒险倾向
- **第二层：狼人杀身份策略**
  - 当前身份、阵营目标、阶段动作和伪装/推理策略
  - 人格层保持稳定，身份策略层随角色和局势变化
- **作用：**
  - LLM 路径和启发式路径都能生成更稳定、更有辨识度的玩家行为
  - 前端可以展示 persona 信息，便于观察不同玩家的风格差异

#### WolfTeamMemory / WolfCoordinator (`wolf_memory.py`)
- **职责：** 狼队共享状态与协同决策
- **核心内容：**
  - `WolfTeamMemory` - 队友列表、公开怀疑度、疑似神职、当前票型、团队投票计划、夜间讨论
  - `WolfVotePlan` - 白天投票目标、策略、是否允许倒钩队友
  - `night_discussion` - 夜间多轮密谈状态，包括 preferred target 和 previous rounds
- **约束：**
  - 狼队记忆只能进入狼人私有决策通道
  - 公开发言和投票理由不能直接读取该记忆

#### HeuristicRoleAgent (`role_agents.py`)
- **职责：** 离线确定性智能体（无需 LLM）
- **策略：**
  - 基于 `SocialBeliefGraph` 选择最可疑目标
  - 预言家优先查验可疑玩家
  - 女巫第一晚救人，后续根据阈值用毒
  - 狼人避免刀队友，并优先遵守夜间讨论形成的 `preferred_target`
  - 遗言根据角色公开关键信息（预言家公开查验结果）
  - 发言结合 persona 语气，避免退化成机械模板

#### SchemaValidator (`schema_validator.py`)
- **职责：** 验证 LLM 输出符合 `AgentAction` schema
- **处理：** JSON 解析 + Pydantic 验证

#### PermissionHooks (`permission_hooks.py`)
- **职责：** 防止智能体输出越权公开内容
- **检查：**
  - 公开动作的敏感文本扫描
  - 公共字段中的隐藏信息泄露
  - 与 `PublicSafetyGuard` 形成双层防线

#### RepairLoop (`repair_loop.py`)
- **职责：** 修复非法动作
- **流程：**
  1. 验证动作合法性
  2. 如果非法，调用 `HeuristicRoleAgent.fallback()` 生成替代动作
  3. 最多修复 2 次，失败则返回 SKIP

#### DiscussionFormatter (`discussion_formatter.py`)
- **职责：** 格式化"法官式"交互消息
- **输出格式：**
  ```json
  {
    "agent": {"player_id": 1, "name": "P1", "role": "seer"},
    "perceive": [
      {"status": "night_info", "name": "system", "message": "夜间死亡: [2]"},
      {"status": "discuss", "name": "P3", "message": "我怀疑 P5 是狼人"}
    ],
    "interact": {"status": "vote", "message": "P3,P4,P5", "result_field": "vote_target"}
  }
  ```

---

### 3. Belief System (信念系统)

**位置：** `backend/app/belief/`

#### SocialBeliefGraph (`graph.py`)
- **职责：** 维护玩家间的怀疑关系图
- **数据结构：**
  - `nodes: dict[int, BeliefNode]` - 玩家节点（suspicion_score, alive）
  - `edges: list[BeliefEdge]` - 有向边（from_id, to_id, weight, reason）
- **更新触发：**
  - `update_from_speech()` - 从发言中提取怀疑关系
  - `update_from_vote()` - 投票增加怀疑权重

#### BeliefScorer (`scorer.py`)
- **职责：** 计算怀疑分数
- **算法：** `most_suspicious_alive()` - 返回存活玩家中怀疑分最高者

#### BeliefUpdater (`updater.py`)
- **职责：** 从文本中提取怀疑关系（简单关键词匹配）

---

### 4. Evolution System (自进化系统)

**位置：** `backend/app/evolution/`

#### TournamentRunner (`tournament.py`)
- **职责：** 运行多局游戏，收集统计数据
- **输出：** `(states, metrics)` - 游戏状态列表 + 胜率/回退率等指标

#### VersionManager (`version_manager.py`)
- **职责：** 策略版本管理
- **目录结构：**
  ```
  backend/app/strategy/versions/
  ├── v0_baseline/          # 基线版本
  │   ├── werewolf.yaml
  │   ├── seer.yaml
  │   ├── metadata.json
  ├── v1_20260522090302/    # 自动生成版本
  │   ├── werewolf.yaml     # 修改后的策略
  │   ├── metadata.json     # 包含 parent、metrics、promoted 状态
  ```
- **关键方法：**
  - `create_version()` - 创建新版本
  - `promote()` - 晋升版本
  - `rollback()` - 回滚版本

#### EvolverAgent (`evolver_agent.py`)
- **职责：** 使用 LLM 生成改进的策略配置
- **输入：** 当前策略 YAML + 坏案例分析
- **输出：** 新的策略 YAML

#### ABTest (`ab_test.py`)
- **职责：** A/B 测试新旧版本
- **流程：**
  1. 运行基线版本 N 局
  2. 运行候选版本 N 局
  3. 比较胜率、回退率
  4. 决定是否晋升

---

### 5. Evaluation System (评估系统)

**位置：** `backend/app/evaluator/`

#### ReportGenerator (`report_generator.py`)
- **职责：** 生成 Markdown 评估报告
- **内容：** 游戏概览、玩家表现、关键事件、胜负分析

#### Metrics (`metrics.py`)
- **职责：** 计算游戏指标
- **指标：**
  - `fallback_rate` - 回退率（使用启发式的比例）
  - `illegal_action_rate` - 非法动作率
  - `avg_speech_length` - 平均发言长度

#### BadCaseMiner (`badcase_miner.py`)
- **职责：** 挖掘失败案例
- **标准：** 高回退率、非法动作、快速失败

#### Leaderboard (`leaderboard.py`)
- **职责：** 维护策略版本排行榜
- **排序：** 综合胜率、合法性、稳定性

#### SelfEvaluator (`self_evaluator.py`)
- **职责：** 交付前自检
- **检查项：**
  - 运行单元测试
  - 运行演示游戏
  - 检查代码质量（ruff, mypy）
  - 生成自评报告

---

### 6. Storage Layer (存储层)

**位置：** `backend/app/storage/`

#### Database (`database.py`)
- **引擎：** SQLAlchemy + SQLite
- **初始化：** `Base.metadata.create_all()`

#### Models (`models.py`)
- **表结构：**
  - `GameModel` - 游戏元数据
  - `PlayerModel` - 玩家信息
  - `EventModel` - 事件日志
  - `AgentTraceModel` - 智能体决策轨迹，可保存 input / decision contract
  - `StrategyVersionModel` - 策略版本
  - `LeaderboardEntryModel` - 排行榜条目
  - `SelfEvaluationReportModel` - 自评报告

#### Repositories (`repositories.py`)
- **职责：** 数据访问层（CRUD 操作）

---

### 7. API Layer (API 层)

**位置：** `backend/app/api/`

#### 核心路由

**games.py** - 游戏管理
- `POST /api/games` - 创建游戏
- `GET /api/games/{game_id}` - 获取游戏状态
- `POST /api/games/{game_id}/start` - 启动游戏
- `POST /api/games/{game_id}/step` - 单步执行
- `POST /api/games/{game_id}/auto-run` - 自动运行
- `POST /api/games/{game_id}/human-action` - 提交人类玩家动作
- `GET /api/games/{game_id}/events` - 获取事件流
- `GET /api/games/{game_id}/replay` - 导出回放
- `GET /api/games/{game_id}/report` - 生成报告

**evolution.py** - 进化系统
- `POST /api/evolution/run` - 运行进化循环
- `GET /api/evolution/versions` - 列出策略版本
- `GET /api/evolution/versions/{version_id}` - 查看策略版本
- `POST /api/evolution/promote/{version_id}` - 晋升策略版本
- `POST /api/evolution/rollback/{version_id}` - 回滚策略版本

**agents.py** - Agent 信息
- `GET /api/agents` - 列出 Agent / 人设信息

**leaderboard.py** - 排行榜
- `GET /api/leaderboard` - 获取排行榜

**replay.py** - 回放分析
- `GET /api/reports/{game_id}` - 获取报告
- `POST /api/counterfactual` - 反事实分析

**health.py** - 健康检查
- `GET /api/health` - 服务状态

#### WebSocket (`websocket/manager.py`)
- **端点：** `WS /ws/games/{game_id}`
- **功能：** 实时推送游戏状态更新
- **消息格式：** `{"type": "snapshot", "data": {...}}`

---

### 8. Frontend Architecture (前端架构)

**位置：** `frontend/src/`

#### 目录结构

```
frontend/src/
├── api/
│   ├── client.ts              # REST 客户端封装
│   └── websocket.ts           # WebSocket 客户端
├── components/
│   ├── GameBoard.tsx          # 圆桌座位布局
│   ├── PlayerSeat.tsx         # 单个玩家座位卡片
│   ├── Timeline.tsx           # 事件时间线
│   ├── InteractionProcessPanel.tsx   # Agent 人设与交互过程面板
│   ├── NightActionPanel.tsx   # 夜间行动展示
│   ├── BeliefGraph.tsx        # D3 信念图可视化
│   ├── VoteGraph.tsx          # D3 投票网络
│   ├── WerewolfReplayHighlights.tsx  # 回放高亮（含遗言气泡）
│   ├── HumanActionPanel.tsx   # 人类玩家行动输入
│   ├── EvolutionDashboard.tsx # 进化系统看板
│   └── SelfEvaluationPanel.tsx # 自评报告面板
├── pages/
│   ├── GameRoom.tsx           # 对局主页面
│   ├── Replay.tsx             # 回放页面
│   ├── EvolutionPage.tsx      # 进化管理页面
│   ├── LeaderboardPage.tsx    # 排行榜页面
│   └── SelfEvaluationPage.tsx # 自评页面
├── stores/
│   ├── gameStore.ts           # Zustand 游戏状态
│   └── evolutionStore.ts      # 进化系统状态
├── App.tsx                    # 应用路由/容器
├── styles.css                 # 全局样式
└── main.tsx                   # 入口
```

#### 核心组件

- **GameRoom** - 对局核心容器，读取 `GameSnapshot` 并驱动对局展示
- **GameBoard** - 圆桌布局，显示所有玩家座位、当前阶段、胜负状态
- **PlayerSeat** - 单玩家卡片，根据 `revealHidden` 决定是否暴露隐藏身份
- **Timeline** - 事件流（夜间死亡、发言、投票、遗言、放逐）
- **WerewolfReplayHighlights** - 法官式回放：将事件流转化为"夜晚→公布→发言→投票→遗言"的剧场化叙事，区分狼队密谈、共识、夜间技能理由和遗言气泡
- **InteractionProcessPanel** - 展示 Agent 人设、行动过程和交互状态
- **NightActionPanel** - 展示夜间技能行动和调试态私有理由
- **BeliefGraph** - 基于 D3 力导向图渲染 `SocialBeliefGraph`，节点大小映射怀疑分
- **EvolutionDashboard** - 调用 `/api/evolution/run` 触发自进化循环，展示版本树和指标

#### 状态管理（Zustand）

```typescript
// gameStore.ts
type Tab = "game" | "replay" | "leaderboard" | "evolution" | "self-eval";

interface GameStore {
  snapshot: GameSnapshot | null;
  revealHidden: boolean;
  activeTab: Tab;
  report: string;
  loading: boolean;
  error: string;
  setSnapshot(snapshot: GameSnapshot): void;
  setRevealHidden(value: boolean): void;
  setActiveTab(tab: Tab): void;
  createGame(): Promise<void>;
  startGame(): Promise<void>;
  autoRun(): Promise<void>;
  loadReport(): Promise<void>;
}
```

#### API 客户端

`api/client.ts` 封装：
- `createGame()` - 创建对局
- `stepGame(gameId)` - 单步推进
- `autoRun(gameId)` - 后端自动跑完整局
- `getGame(gameId, revealHidden)` - 拉取快照并控制是否揭示隐藏信息
- `getReport(gameId)` - 获取 Markdown 报告
- `getLeaderboard()` - 获取排行榜
- `runEvolution()` - 启动进化循环
- `getSelfEvaluation()` - 获取自评报告

---

## 数据流详解

### 一局游戏的完整生命周期

```
1. 创建对局
   POST /api/games {mode: "9p", llm_mode: "mimo"}
        ↓
   WerewolfEngine.setup_game() → 分配角色 → 写入 SQLite
        ↓
   返回 game_id

2. 前端连接
   WS /ws/games/{game_id}  ←→  ConnectionManager
        ↓
   前端展示初始 GameSnapshot

3. 引擎驱动循环
   engine.step()  →  Phase transition
        ↓
   各阶段调用 AgentRunner.decide(player_id, action_type)
        ↓
   ContextProjector.project() → 玩家专属 Observation
        ↓
   AgentInputEnvelope.from_runtime() → 结构化输入契约
        ↓
   PromptBuilder.build() → 私有决策 messages
        ↓
   DeepSeekClient.complete_json() / HeuristicRoleAgent.decide()
        ↓
   SchemaValidator + RuleExecutor + RepairLoop
        ↓
   如为公开动作：PublicActionIsolationPolicy → build_public_messages()
        ↓
   PublicSafetyGuard + PermissionHooks
        ↓
   AgentDecisionEnvelope.from_action()
        ↓
   写入 GameEvent + AgentTrace 到 GameState
        ↓
   ConnectionManager.broadcast() → WebSocket 推送

4. 阶段流转
   SETUP → NIGHT_START → WEREWOLF_KILL → SEER_CHECK → WITCH_ACTION
   → NIGHT_RESOLUTION → DAY_ANNOUNCEMENT → [LAST_WORDS（夜死玩家）]
   → SPEECH → VOTE → EXILE_RESOLUTION → [LAST_WORDS（如有放逐）]
   → [HUNTER_SHOT（如猎人）→ LAST_WORDS] → WIN_CHECK
   → 回到 NIGHT_START 或 GAME_END

5. 结束
   GAME_END → 持久化最终状态 → 生成 Markdown 报告
            → 更新 Leaderboard
```

### 智能体决策管道

```
观察生成        Observation = ContextProjector.project(state, player_id)
   ↓             - public: 全场可见
                 - private: 自己的角色、技能历史
                 - role_extras: 队友/查验/药品状态

输入契约        input = AgentInputEnvelope.from_runtime(...)
   ↓             - visibility: private_decision
                 - action_request: requested_action + allowed_actions
                 - public_observation / private_observation / role_extras
                 - strategy_context / policy_context

私有提示        messages = PromptBuilder.build(..., input_contract=input)
   ↓             - 角色身份 + 策略 YAML
                 - 双层人设 contract
                 - Agent I/O Contract
                 - 输出 JSON schema

私有决策        response = llm_client.complete_json(messages)
   ↓             - 主路径：MiMo-V2.5-Pro
                 - Mock 路径：MockLLMClient / HeuristicRoleAgent

格式校验        action = SchemaValidator.parse(response)
   ↓             失败 → RepairLoop 重试一次

规则校验        RuleExecutor.validate_action(state, action)
   ↓             非法 → HeuristicRoleAgent.fallback()
                 修复仍非法 → SKIP

公开表达        如果 action_type 是 speech / vote / last_words:
   ↓             public_input = input.public_expression_view(...)
                 public_messages = PromptBuilder.build_public_messages(...)
                 PublicActionIsolationPolicy.validate_public_response()
                 merge_public_response()

安全闸          PublicSafetyGuard.sanitize_public_text()
   ↓             PermissionHooks.action_mentions_forbidden_identity()
                 compress_public_speech()

决策契约        decision = AgentDecisionEnvelope.from_action(...)
   ↓             - private_intent
                 - public_utterance
                 - executable_command
                 - policy_checks

记录轨迹        state.traces.append(AgentTrace(..., input_contract, decision_contract))

执行动作        engine 根据 ActionType 更新 GameState
```

---

## 配置系统

### 环境变量（`.env`）

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `XIAOMI_BASE_URL` | `https://token-plan-cn.xiaomimimo.com/v1` | MiMo API 基础地址 |
| `XIAOMI_API_KEY` | - | API 密钥 |
| `XIAOMI_MODEL` | `mimo-v2.5-pro` | 模型 ID |
| `DEEPSEEK_BASE_URL` | - | OpenAI 兼容接口备用基础地址 |
| `DEEPSEEK_API_KEY` | - | API Key 备用环境变量 |
| `DEEPSEEK_MODEL` | - | 模型 ID 备用环境变量 |
| `AGENT_USE_LLM` | `false` | 是否启用真实 LLM；关闭时走 Mock / 启发式 |
| `DATABASE_URL` | `sqlite:///./werewolf.db` | 数据库地址 |
| `DEV_SELF_EDIT_CODE` | `false` | 是否允许自进化模块编辑代码 |

### Prompt 构造与策略目录

当前项目没有独立的 `backend/app/prompts/` 模板目录，Prompt 由 `PromptBuilder` 动态构造：

- 角色身份、阵营目标和当前阶段动作
- Agent I/O Contract 中的结构化输入
- 双层角色扮演 profile
- 策略 YAML
- 输出 JSON schema
- 公开表达隔离指令

策略文件位于：

```
backend/app/strategy/
├── default_strategies/
│   ├── werewolf.yaml
│   ├── seer.yaml
│   ├── witch.yaml
│   ├── hunter.yaml
│   └── villager.yaml
├── versions/
│   └── v0_baseline/
└── strategy_loader.py
```

### Strategy YAML 格式

```yaml
# backend/app/strategy/versions/v0_baseline/werewolf.yaml
role: werewolf
version: v0_baseline
heuristics:
  prefer_kill_top_suspect: true   # 优先刀怀疑度最高的好人
  avoid_self_expose: true         # 避免暴露身份
  speech_template: |-
    我观察 P{target} 的发言比较跳，建议大家重点关注。
playbook:
  - phase: speech
    rule: cast_doubt_on_villager_with_low_belief
  - phase: vote
    rule: align_with_majority_unless_targeting_wolf
```

---

## 项目目录结构

```
ai-werewolf/
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI 路由
│   │   ├── core/             # 配置、OpenAI 兼容 LLM 客户端
│   │   ├── game/             # 游戏引擎（engine, state, rules, phases, events, public_safety）
│   │   ├── harness/          # 智能体框架（contracts, isolation_policy, persona, wolf_memory）
│   │   ├── belief/           # 信念图系统
│   │   ├── evolution/        # 自进化系统
│   │   ├── evaluator/        # 评估和报告
│   │   ├── storage/          # 数据持久化
│   │   ├── strategy/         # 策略版本目录
│   │   ├── websocket/        # WebSocket 管理
│   │   └── main.py           # FastAPI 入口
│   ├── tests/                # pytest 测试
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/              # REST / WebSocket 客户端
│   │   ├── components/       # 对局、回放、人设、夜间行动和图可视化组件
│   │   ├── pages/            # 页面容器
│   │   └── stores/           # Zustand 状态管理
│   ├── public/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── Dockerfile
├── docker-compose.yml        # 多服务编排
├── Makefile                  # 构建脚本
├── .env.example
├── README.md
└── ARCHITECTURE.md           # 本文档
```

---

## 部署

### 本地开发

```bash
# 后端
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --app-dir backend --reload --port 8000

# 前端
cd frontend
npm install
npm run dev    # http://localhost:5173
```

### Docker Compose

```bash
docker compose up --build
# backend: http://localhost:8000
# frontend: http://localhost:5173
# redis: localhost:6379
```

### Makefile 常用命令

| 命令 | 作用 |
|------|------|
| `make install` | 安装前后端依赖 |
| `make test` | 运行后端 pytest |
| `make demo` | 启动一局演示游戏 |
| `make evolve` | 运行一轮自进化循环 |
| `make self-eval` | 运行自评报告 |
| `make lint` | ruff 检查 |
| `make typecheck` | compileall 静态编译检查 |

---

## 测试策略

### 单元测试（pytest）

测试目录为 `backend/tests/`，当前覆盖规则引擎、信息隔离、Agent Contract、前后端 API、回放、自进化和角色动作。

关键测试：
- `test_agent_io_contract.py` - 验证 input / decision contract、executable command 和公开表达 contract
- `test_information_isolation.py` - 验证 `ContextProjector` 不泄露隐藏信息
- `test_public_safety.py` - 验证公开文本安全闸与逻辑压缩
- `test_wolf_coordination.py` - 验证狼队共享记忆、多轮夜聊、共识同步和公开 prompt 隔离
- `test_two_layer_roleplay.py` - 验证双层角色扮演 profile
- `test_engine_flow.py` - 验证阶段流转、夜死遗言时序和胜负判定
- `test_api_websocket.py` - 验证 API 与 WebSocket 快照
- `test_replay.py` - 验证事件回放
- `test_evolution_loop.py` - 验证自进化闭环

### 集成测试

- `test_api_websocket.py` - 创建对局、单步推进、获取快照和 WebSocket 广播
- `test_role_actions.py` - 夜间技能、猎人开枪、动作合法性
- `test_win_condition.py` - 好人 / 狼人胜负条件

### 当前验证基线

```bash
python -m pytest backend/tests -q
# 43 passed

python -m ruff check backend/app backend/tests
# All checks passed

python -m compileall -q backend/app
npm run build
```

### 评估指标

- **胜率**：狼人 vs 好人阵营
- **回退率（fallback_rate）**：智能体使用启发式而非 LLM 的比例
- **非法动作率**：被 `RuleExecutor` 拒绝的动作占比
- **平均游戏长度**：天数 / 阶段数
- **遗言公开率**：预言家在出局前公开查验结果的比例

---

## 关键设计亮点

### 1. Agent I/O Contract

系统不再把 Agent 交互视为一段自由聊天，而是拆成四层：

- `AgentInputEnvelope`：调度器发给 Agent 的结构化输入
- `PrivateIntent`：Agent 的私有策略和推理意图
- `PublicUtterancePlan`：可公开的表达计划
- `ExecutableCommand`：游戏引擎真正执行的命令

这让多 Agent 行为可以被测试、追踪、审计和复盘。

### 2. 企业级公私通道隔离

信息隔离不是简单删词，而是运行时边界：

- `ContextProjector` 决定每个玩家能看到什么
- `PublicActionIsolationPolicy` 把私有决策通道和公开表达通道分开
- `PublicSafetyGuard` 在文本进入公开状态前做最后检查
- `PermissionHooks` 对公共字段做二次防护

因此狼人可以在私有通道里读取狼队记忆和夜间共识，但公开发言/投票理由的 prompt 根本拿不到这些私有字段。

### 3. 双层角色扮演 Agent

每个玩家有两层身份：

- 虚拟玩家人格：姓名、职业、说话风格、习惯、压力反应、推理偏好
- 狼人杀身份：狼人、预言家、女巫、猎人、平民等游戏角色

人格层保证“这个人像同一个人”，身份层保证“这个人在当前阵营下会做正确策略”。

### 4. 狼队共享记忆与多轮夜聊

狼人阵营有专用协同层：

- `WolfTeamMemory` 记录队友、公开怀疑度、票型、疑似神职和团队计划
- `WolfCoordinator` 生成白天投票计划，避免狼人无故互投
- 夜晚狼人会多轮密谈，直到刀口一致或达到 `max_wolf_discussion_rounds`
- 上一轮讨论的 `preferred_target` 会进入下一轮 prompt，避免“上一轮同意 P1，下一轮又无视”的断层

### 5. 事件溯源（Event Sourcing）

所有游戏变化通过 `GameEvent` 记录：
- `GameState` 可从空状态 + 事件流完全重建
- 支持回放（Replay）和反事实分析（Counterfactual）
- 序列化为 JSON 后可跨语言消费

### 6. 细粒度阶段推进

`step()` 现在按可观察阶段推进：

```
SETUP → NIGHT_START → WEREWOLF_KILL → SEER_CHECK → WITCH_ACTION
→ NIGHT_RESOLUTION → DAY_ANNOUNCEMENT → LAST_WORDS → SPEECH
→ VOTE → EXILE_RESOLUTION → WIN_CHECK
```

前端不会长时间停在“六个 agent 已就绪”或“正在判断胜负”，而是能持续看到阶段变化。

### 7. 夜间理由与遗言时序

- 预言家查验、女巫救/毒会记录 `private_reason`，在调试/揭示模式下可展示
- 夜晚被刀或被毒的玩家不会立刻遗言
- 系统先进入 `DAY_ANNOUNCEMENT` 公布昨夜信息，再触发夜死玩家遗言
- 前端在遗言事件之后清空气泡，避免遗言内容残留到下一帧

### 8. 自进化闭环

```
基线策略 v0
   ↓ 锦标赛 → metrics
   ↓ BadCaseMiner → 失败案例
   ↓ EvolverAgent (LLM) → 新策略 v1
   ↓ A/B Test (v0 vs v1)
   ↓ 通过：promote v1 / 失败：保留 v0
   ↓ 下一轮迭代
```

所有版本记录在 `strategy/versions/` 和 `StrategyVersionModel` 中，支持回滚。

### 9. 法官式交互（Discussion Formatter）

`DiscussionFormatter` 将游戏事件转化为类似真人狼人杀法官的"感知-互动"双段消息，让 LLM 以更自然的视角参与对话。

### 10. 修复循环（Repair Loop）

`AgentRunner` 在 LLM 输出非法时调用 `HeuristicRoleAgent.fallback()`，保证游戏永不卡死：
- Schema 解析失败 → 重试
- 动作非法 → 启发式替代
- 启发式仍失败 → SKIP（跳过该玩家本回合）

### 11. 混合智能体（Hybrid Agents）

每个对局可选择真实 LLM 或 Mock / 启发式路径：

- LLM：调用 MiMo-V2.5-Pro 等 OpenAI 兼容模型
- Mock：无 API Key 时返回结构化 skip，再由启发式兜底
- Human：通过 `/api/games/{id}/human-action` 由人类提交动作

---

## 扩展点

- **新增角色**：在 `app/game/roles.py` 添加角色、`RuleExecutor` 增加合法动作、`HeuristicRoleAgent` 增加启发式，并补充策略 YAML
- **新增 LLM 后端**：扩展 `backend/app/core/llm_client.py` 中的 OpenAI 兼容客户端封装
- **新增 Agent Contract 字段**：优先在 `contracts.py` 增加字段和测试，再接入 `AgentRunner`
- **新增隔离策略**：在 `isolation_policy.py` / `public_safety.py` 增加策略，并用 `test_public_safety.py` 或 `test_agent_io_contract.py` 固化
- **自定义评估指标**：在 `evaluator/metrics.py` 添加计算逻辑
- **新版本策略**：通过 `VersionManager.create_version()` 或 `EvolverAgent` 自动生成
- **新前端可视化**：在 `frontend/src/components/` 添加组件，订阅 `gameStore`

---

## 参考资料

- 项目仓库：`pFedMMA/ai-werewolf`
- LLM 模型：[小米 MiMo-V2.5-Pro](https://github.com/XiaomiMiMo)
- FastAPI 文档：https://fastapi.tiangolo.com/
- React 19 文档：https://react.dev/
- D3.js 文档：https://d3js.org/

---

*文档最后更新：2026-05-24*
