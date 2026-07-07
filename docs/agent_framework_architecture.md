# AI Werewolf Agent Framework Architecture

本文档基于根目录 `ARCHITECTURE.md`，并对照当前代码中的 `WerewolfEngine`、`AgentRunner`、`ContextProjector`、`PlayerAgentProfile`、`HeuristicRoleAgent` 和 LLM 调用链，整理出系统架构与 Agent 框架图。

## 1. Overall System Architecture

```mermaid
flowchart TB
    subgraph FE["Frontend: React + Zustand + D3"]
        UI["GameRoom / Replay / Evolution / Leaderboard"]
        Store["gameStore / evolutionStore"]
        ApiClient["REST + WebSocket client"]
    end

    subgraph BE["Backend: FastAPI"]
        Api["API routers<br/>/api/games /api/evolution /api/leaderboard /api/agents"]
        Ws["WebSocket manager"]
        Engine["WerewolfEngine<br/>phase loop and action execution"]
        Rules["RuleExecutor<br/>legal actions and public player view"]
        Agent["AgentRunner<br/>agent decision harness"]
        Projector["ContextProjector<br/>information isolation"]
        Belief["SocialBeliefGraph<br/>speech and vote suspicion graph"]
        Strategy["StrategyLoader<br/>role YAML and versions"]
        Evolution["Evolution / Evaluator<br/>tournament, bad cases, reports, A/B"]
        Storage["State storage<br/>GAME_STORE + SQLite/SQLAlchemy models"]
    end

    subgraph Model["Model and fallback"]
        Llm["DeepSeekClient<br/>MiMo/OpenAI-compatible chat completions"]
        Mock["MockLLMClient / HeuristicRoleAgent"]
    end

    UI --> Store --> ApiClient
    ApiClient -- "REST" --> Api
    ApiClient -- "WebSocket" --> Ws
    Api --> Engine
    Engine --> Rules
    Engine --> Belief
    Engine -- "decide(player_id, action_type)" --> Agent
    Agent --> Projector
    Agent --> Strategy
    Agent --> Belief
    Agent -- "optional JSON action request" --> Llm
    Llm -. "disabled, missing key, or rejected output" .-> Mock
    Mock --> Agent
    Agent -- "AgentTrace + AgentAction" --> Engine
    Engine -- "GameEvent / public snapshot" --> Storage
    Engine -- "broadcast snapshot" --> Ws
    Evolution --> Engine
    Evolution --> Strategy
    Evolution --> Storage
```

## 2. Agent Decision Harness

```mermaid
flowchart LR
    State["GameState<br/>players, phase, events, traces, belief"] --> Runner["AgentRunner.decide()"]

    Runner --> Profile["PlayerAgentRegistry.ensure()<br/>load/create PlayerAgentProfile"]
    Profile --> Overlay["strategy_overlay()<br/>aggression, suspicion threshold, speech weight"]

    Runner --> Projector["ContextProjector.project()"]
    Projector --> Public["public observation<br/>alive/dead players, speeches, votes, public timeline"]
    Projector --> Private["private observation<br/>self role, faction, skills, private results"]
    Projector --> Extras["role extras<br/>wolf teammates, seer checks, witch victim, hunter targets"]

    Runner --> Formatter["DiscussionFormatter<br/>judge-style perceive/interact input"]
    Runner --> Merge["deep_merge_strategy()<br/>YAML strategy + profile overlay + formatted input"]
    Overlay --> Merge
    Formatter --> Merge

    Merge --> Heuristic["HeuristicRoleAgent.decide()<br/>deterministic baseline action"]
    Runner --> UseLlm{"state.config.use_llm?"}

    UseLlm -- "no" --> Candidate["candidate AgentAction"]
    UseLlm -- "yes" --> Prompt["PromptBuilder.build_messages()<br/>role prompt + observation + output contract"]
    Prompt --> Llm["DeepSeekClient.complete_json()<br/>MiMo/OpenAI-compatible endpoint or mock"]
    Llm --> Validator["SchemaValidator.parse()<br/>JSON + Pydantic AgentAction"]
    Validator --> Hooks["PermissionHooks<br/>forbidden hidden-info leakage scan"]
    Hooks --> Accept{"schema ok and permission ok?"}
    Accept -- "yes" --> Candidate
    Accept -- "no" --> Heuristic
    Heuristic --> Candidate

    Candidate --> Repair["RepairLoop.repair()"]
    Repair --> Rules["RuleExecutor.validate_action()"]
    Rules -- "legal" --> Trace["AgentTrace<br/>observation, prompt summary, raw output, action, legality"]
    Rules -- "illegal" --> Fallback["HeuristicRoleAgent.fallback()<br/>max 2 repairs, then skip"]
    Fallback --> Rules

    Trace --> Learn["PlayerAgentProfile.learn_from_trace()<br/>fallback/repair counters and style update"]
    Learn --> Profiles["state.agent_profiles"]
    Trace --> Traces["state.traces"]
    Trace --> History["player.action_history"]
    Profiles --> State
    Traces --> State
    History --> State
```

## 3. Runtime Sequence

```mermaid
sequenceDiagram
    participant UI as Frontend
    participant API as FastAPI /api/games
    participant Engine as WerewolfEngine
    participant Runner as AgentRunner
    participant Projector as ContextProjector
    participant Policy as HeuristicRoleAgent or LLM
    participant Rules as RuleExecutor
    participant State as GameState

    UI->>API: POST /api/games/{game_id}/step
    API->>Engine: step(state)
    Engine->>Runner: decide(player_id, preferred_action, belief, strategy)
    Runner->>Projector: project(state, player_id)
    Projector-->>Runner: Observation(public, private, role_extras)
    Runner->>Runner: format discussion input and merge strategy overlay
    Runner->>Policy: generate candidate AgentAction
    alt use_llm is true
        Policy-->>Runner: raw JSON response
        Runner->>Runner: schema validation and permission hook scan
    end
    Runner->>Rules: validate_action(state, player_id, action)
    alt invalid action
        Runner->>Policy: fallback(observation, reason)
        Runner->>Rules: validate fallback action
    end
    Runner->>State: append AgentTrace, update profile and action history
    Runner-->>Engine: AgentTrace + fallback flag
    Engine->>State: apply action, append GameEvent, update belief
    API-->>UI: serialized GameSnapshot
```

## 4. Agent Framework Notes

- `ContextProjector` 是信息隔离边界：所有 agent 只拿到 `Observation`，其中公开信息、个人私有信息和角色额外信息分层。
- `AgentRunner` 不是单个角色策略，而是统一的决策编排器：投喂观察、合并策略、调用启发式或 LLM、校验动作、修复非法输出、记录轨迹。
- `HeuristicRoleAgent` 同时承担两种职责：无 LLM 时的确定性智能体，以及 LLM 输出失败/非法时的 fallback。
- `PlayerAgentProfile` 让每个玩家有轻量状态：根据 fallback、repair、发言和投票阶段更新风险偏好、发言权重和投票焦点。
- `AgentTrace` 是审计和复盘核心：保留观察、提示摘要、原始输出、最终动作、修复次数和合法性结果。
