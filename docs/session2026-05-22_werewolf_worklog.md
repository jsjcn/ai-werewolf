# AI 狼人杀多 Agent 项目本次会话工作记录

记录日期：2026-05-23  
项目目录：`D:\code\大作业\媒体计算\pFedMMA\ai-werewolf`  
运行页面：`http://127.0.0.1:5173/`  
后端接口：`http://127.0.0.1:8000/`

## 1. 本次会话目标概述

本次会话围绕“AI 狼人杀多 Agent 项目”进行了项目搭建、后端 Agent 架构、外部大模型接入、角色策略设计、前端交互回放页面、参考页面对齐、测试验证和文档补充等工作。

用户提出的核心要求可以归纳为以下几类：

1. 每个玩家都必须是一个独立 Agent。
2. 每个 Agent 要具备自我进化能力。
3. 每一轮讨论、发言、投票、夜间技能之后，要将上一轮内容格式化后作为 Agent 的下一次输入。
4. 要外接大模型 API，而不是只做本地规则模拟。
5. 页面要展示完整游戏过程中角色之间的交互，包括发言、讨论、思考、决策、投票、技能等。
6. UI 要参考 `https://whoisspy.ai/#/index` 页面中 `Replay Highlights` 下的 `Werewolf` 动图。
7. 不同角色必须有明确的博弈策略设计，且行为差异明显。
8. 后续又进一步要求：参考页面中间区域主要展示发言、投票、阶段过程文字，不展示 Agent 思考文字；游戏结束后动图/轮播应停止。

本次会话已围绕这些要求完成了一个可运行的 `ai-werewolf` 子项目，并进行了多轮迭代。

## 2. 参考资料与输入材料

用户在会话中提供或提到的资料包括：

1. `C:/Users/ADMIN/Downloads/AI_Werewolf_Codex_Prompt.md`
2. `D:\code\py\Agent\AI狼人杀.pdf`
3. `C:\Users\ADMIN\Desktop\狼人杀.docx`
4. `C:/Users/ADMIN/Desktop/狼人杀.png`
5. 参考网站：`https://whoisspy.ai/#/index`
6. 页面参考位置：`Replay Highlights` 下的 `Werewolf` 动图

由于参考网站属于实时网页，并且用户明确要求“参考这个页面”，本次会话中使用浏览器和 bundle 源码观察了该页面的布局结构，重点参考的是 Werewolf replay 的视觉与交互方式，而不是复制业务代码。

## 3. 密钥与安全处理

用户在会话中提供了 API key。处理原则如下：

1. 不在 Markdown 文档中记录密钥明文。
2. 不在最终回复中回显密钥。
3. 不应将真实密钥写入可提交代码或公开文档。
4. 后端配置采用环境变量读取方式。

当前配置文件位置：

```text
ai-werewolf/backend/app/core/config.py
```

当前支持的环境变量包括：

```text
XIAOMI_API_KEY
DEEPSEEK_API_KEY
XIAOMI_BASE_URL
DEEPSEEK_BASE_URL
XIAOMI_MODEL
DEEPSEEK_MODEL
AGENT_USE_LLM
```

说明：

1. `Settings.deepseek_api_key` 会优先读取 `XIAOMI_API_KEY`，其次读取 `DEEPSEEK_API_KEY`。
2. `Settings.deepseek_base_url` 会优先读取 `XIAOMI_BASE_URL`，其次读取 `DEEPSEEK_BASE_URL`，默认值为 OpenAI-compatible endpoint。
3. `Settings.deepseek_model` 会优先读取 `XIAOMI_MODEL`，其次读取 `DEEPSEEK_MODEL`。
4. `AGENT_USE_LLM=true` 时才会调用外部模型。
5. `.env` 通过 `_load_dotenv()` 自动加载，但真实密钥不应进入 Git。

## 4. 项目整体结构

本次会话的主要工作集中在：

```text
ai-werewolf/
  backend/
    app/
      api/
      belief/
      core/
      evaluator/
      evolution/
      game/
      harness/
      strategy/
      storage/
  frontend/
    src/
      api/
      components/
      pages/
      stores/
  prompts/
  docs/
  scripts/
  tests/
```

项目定位：

1. 后端：FastAPI + Python，负责狼人杀规则、状态机、Agent 调用、策略加载、事件日志、复盘报告、自进化评估。
2. 前端：React + Vite + TypeScript，负责展示房间、回放、玩家发言、阶段过程、昼夜切换、投票与技能结果。
3. Agent Harness：负责为每个玩家构造私有视角输入、调用大模型、校验 JSON 输出、修复非法动作、记录 trace。
4. Strategy YAML：为每类角色定义可进化策略。
5. Prompts：为不同角色提供独立系统提示词。

## 5. 后端规则引擎工作

### 5.1 游戏状态建模

核心状态文件：

```text
ai-werewolf/backend/app/game/state.py
```

关键模型：

1. `PlayerState`
2. `GameConfig`
3. `AgentTrace`
4. `GameState`

`PlayerState` 负责记录每个玩家的：

1. `id`
2. `seat`
3. `name`
4. `role`
5. `faction`
6. `alive`
7. `is_human`
8. `strategy_version`
9. `claimed_role`
10. `vote_target`
11. `death_reason`
12. `private_results`
13. `action_history`
14. `skill_state`

`GameConfig` 负责控制：

1. 玩家数量。
2. 随机种子。
3. 胜利条件。
4. 猎人被毒是否能开枪。
5. 狼人是否允许自刀。
6. 预言家是否能查死人。
7. 平票策略。
8. 最大天数。
9. 是否启用 LLM。
10. 策略版本。
11. 讨论超时时间。
12. 重试次数。
13. 最大发言字数。

### 5.2 规则引擎与阶段流转

核心文件：

```text
ai-werewolf/backend/app/game/engine.py
```

本次会话实现或完善的规则流程包括：

1. 房间创建。
2. 玩家身份分配。
3. 夜晚开始。
4. 狼人选择击杀目标。
5. 预言家查验。
6. 女巫救人或毒人。
7. 夜晚结算。
8. 白天死亡公告。
9. 玩家依次发言。
10. 玩家投票。
11. 放逐结算。
12. 胜负判定。
13. 游戏结束事件。

当前默认演示使用 6 人局，更贴合用户提供的课堂/作业版狼人杀材料：

```text
2 狼人 + 2 平民 + 1 预言家 + 1 女巫
```

引擎仍保留 9 人局和猎人扩展能力，便于测试和后续扩展。

## 6. 每个玩家都是 Agent 的实现

### 6.1 PlayerAgentProfile

核心文件：

```text
ai-werewolf/backend/app/harness/player_agent.py
```

每个玩家都有独立的 `PlayerAgentProfile`，其中记录：

1. `player_id`
2. `name`
3. `role`
4. `strategy_version`
5. `games_played`
6. `turns_observed`
7. `fallback_count`
8. `repair_count`
9. `speech_weight`
10. `vote_focus`
11. `risk_tolerance`
12. `personal_notes`

这使得每个玩家不只是一个函数调用，而是拥有独立状态、独立策略版本、独立历史记录的 Agent。

### 6.2 Agent 自我演化字段

`PlayerAgentProfile.learn_from_trace()` 会根据每次 trace 调整部分行为参数：

1. 如果触发 fallback，则降低风险偏好。
2. 如果动作被 repair，则提升投票聚焦度。
3. 如果处于发言阶段，则提高发言权重。
4. 如果处于投票阶段，则提高投票聚焦度。

这些调整通过 `strategy_overlay()` 注入下一次策略：

```text
style.aggression
style.suspicion_threshold
speech.accuse_strength
agent_evolution.turns_observed
agent_evolution.fallback_count
agent_evolution.repair_count
```

因此每个 Agent 的后续行为会受到前面表现的影响。

### 6.3 Agent 注册与恢复

`PlayerAgentRegistry.ensure()` 负责：

1. 如果当前玩家还没有 profile，则从 `PlayerState` 创建。
2. 如果状态里已经存在 `agent_profiles`，则恢复旧 profile。
3. 每次行动后通过 `export()` 写回 `GameState.agent_profiles`。

这保证了多轮游戏过程中 Agent 状态不会丢失。

## 7. 每轮讨论和发言格式化为 Agent 输入

### 7.1 DiscussionFormatter

核心文件：

```text
ai-werewolf/backend/app/harness/discussion_formatter.py
```

`DiscussionFormatter.format_for_agent()` 会为每个玩家生成 judge-style 输入：

```json
{
  "agent": {},
  "perceive": [],
  "interact": {},
  "constraints": {}
}
```

其中：

1. `agent` 表示当前 Agent 的玩家编号、角色、策略版本。
2. `perceive` 表示该 Agent 当前可见的信息流。
3. `interact` 表示本轮要求 Agent 做什么。
4. `constraints` 表示最大字数、超时、重试次数和 JSON 输出要求。

### 7.2 不同事件如何进入 Agent 输入

已经格式化进入输入的事件包括：

1. 夜晚击杀结果。
2. 预言家自己的查验结果。
3. 女巫自己的用药结果。
4. 白天死亡公告。
5. 其他玩家发言。
6. 玩家投票。
7. 放逐结果。
8. 游戏结束结果。

例如：

1. 狼人能看到狼队目标信息。
2. 预言家只能看到自己的查验结果。
3. 女巫只能看到自己的用药信息。
4. 平民只能看到公开讨论和投票。

这满足了用户要求的：

> 每一轮讨论和发言之后，要将讨论和发言的内容格式化作为每个 agent 输入，让 agent 思考下一步该怎么做。

### 7.3 AgentRunner 如何使用格式化输入

核心文件：

```text
ai-werewolf/backend/app/harness/agent_runner.py
```

调用流程：

1. 获取当前玩家。
2. 确保该玩家有独立 `PlayerAgentProfile`。
3. 通过 `ContextProjector` 生成私有视角 observation。
4. 通过 `DiscussionFormatter` 生成格式化输入。
5. 将格式化输入写入 Agent profile 的观察历史。
6. 将角色策略和 Agent 自进化 overlay 合并。
7. 将 `formatted_discussion_input` 注入策略。
8. 使用启发式 Agent 生成保底动作。
9. 如果启用 LLM，则调用外部大模型。
10. 校验模型 JSON 输出。
11. 通过权限钩子防止泄露隐藏身份。
12. 通过 repair loop 修复非法动作。
13. 记录 `AgentTrace`。
14. 让 Agent 从 trace 学习。
15. 写回 `agent_profiles`、`action_history`、`traces`。

## 8. 外接大模型 API

### 8.1 OpenAI-compatible 客户端

核心文件：

```text
ai-werewolf/backend/app/core/llm_client.py
```

类名：

```text
DeepSeekClient
```

虽然类名为 `DeepSeekClient`，但实现上是 OpenAI-compatible Chat Completions 客户端，可以通过环境变量切换不同供应商、base URL 和模型。

请求接口：

```text
POST {base_url}/chat/completions
```

请求 payload 关键字段：

```json
{
  "model": "...",
  "messages": [],
  "temperature": 0.2,
  "max_tokens": 600,
  "response_format": {"type": "json_object"}
}
```

### 8.2 超时与重试

本次会话中增加或确认了：

1. 默认超时时间。
2. 单次讨论超时时间。
3. 重试次数。
4. Provider HTTP 错误解析。
5. JSON 解析失败处理。
6. 请求失败时抛出清晰 `LLMError`。

### 8.3 PromptBuilder 中文输出约束

核心文件：

```text
ai-werewolf/backend/app/harness/prompt_builder.py
```

已经加入：

```text
language: zh-CN
```

并要求：

1. 所有可读文本字段必须使用中文。
2. 不得输出完整隐藏身份表或未经允许的私密信息。
3. 只输出一个 JSON object，不要 Markdown。
4. `speech` 必须是中文公开发言或 `null`。
5. `public_reason` 必须是中文公开理由。
6. `private_decision_summary` 必须是中文审计摘要，不输出隐藏推理链。
7. `risk_assessment` 必须是中文风险评估。
8. `expected_team_benefit` 必须是中文阵营收益。

这解决了前面模型输出部分英文的问题。

## 9. 角色 Prompt 设计

本次会话整理和强化了不同角色的 Prompt：

```text
ai-werewolf/prompts/werewolf.md
ai-werewolf/prompts/seer.md
ai-werewolf/prompts/witch.md
ai-werewolf/prompts/villager.md
ai-werewolf/prompts/hunter.md
```

### 9.1 狼人 Prompt

核心定位：

1. 隐藏狼人身份。
2. 误导好人投票。
3. 夜晚协同刀掉关键好人。
4. 不能暴露狼队友。
5. 白天可以伪装、悍跳、倒钩、冲锋或卖队友。

### 9.2 预言家 Prompt

核心定位：

1. 用夜晚查验建立真实信息链。
2. 白天带领好人归票。
3. 只能报真实查验。
4. 不能伪造未查验结果。

### 9.3 女巫 Prompt

核心定位：

1. 用解药和毒药追轮次收益。
2. 保护关键好人。
3. 毒掉高狼面玩家。
4. 不轻易暴露女巫身份。

### 9.4 平民 Prompt

核心定位：

1. 只根据公开发言和投票推理。
2. 不能假称有夜间信息。
3. 不能伪造神职能力。
4. 帮助好人归票狼人。

### 9.5 猎人 Prompt

核心定位：

1. 隐藏猎人身份。
2. 被放逐或合法死亡触发时带走最高狼面目标。
3. 平时像普通好人推理。
4. 被抗推时可以声明猎人身份震慑。

## 10. 博弈策略 YAML 设计

策略目录：

```text
ai-werewolf/backend/app/strategy/default_strategies/
```

当前角色策略文件：

```text
hunter.yaml
seer.yaml
villager.yaml
werewolf.yaml
witch.yaml
```

同时同步了 baseline 版本：

```text
ai-werewolf/backend/app/strategy/versions/v0_baseline/
```

### 10.1 狼人策略

文件：

```text
ai-werewolf/backend/app/strategy/default_strategies/werewolf.yaml
```

核心目标：

```text
hide_wolf_identity_and_control_vote
```

主要博弈设定：

1. 信息集：知道自己和狼队友。
2. 收益：狼队生存或好人阵营被消灭。
3. 均衡倾向：在伪装、倒钩、跟票之间混合策略。
4. 欺骗预算：高。
5. 协同需求：高。

关键行为参数：

1. `bluffing: 0.78`
2. `aggression: 0.64`
3. `teammate_protection: 0.38`
4. `seer_hunting: 0.84`
5. `vote_following: 0.36`
6. `bussing_threshold: 0.72`
7. `anti_spew: 0.82`

白天话术策略：

1. 避免说出队友。
2. 制造两个好人嫌疑目标。
3. 轻踩真预言家。
4. 当队友成为最高嫌疑时可以倒钩。

夜晚目标优先级：

1. 已确认预言家。
2. 女巫或猎人跳身份者。
3. 被信任的平民。
4. 安静低痕迹好人。

### 10.2 预言家策略

文件：

```text
ai-werewolf/backend/app/strategy/default_strategies/seer.yaml
```

核心目标：

```text
build_public_truth_chain_and_lead_good_team_vote
```

主要博弈设定：

1. 信息集：只知道自己的查验结果。
2. 收益：最大化可验证阵营信息。
3. 均衡倾向：当信息价值高于被刀风险时真实报验。
4. 欺骗预算：无。
5. 协同需求：与好人阵营高度协同。

关键行为参数：

1. `aggression: 0.58`
2. `trust_threshold: 0.50`
3. `suspicion_threshold: 0.38`
4. `reveal_threshold: 0.55`
5. `leadership: 0.80`

白天策略：

1. 只报真实查验。
2. 查到狼后给归票计划。
3. 留下一轮查验计划。
4. 当被查验好人受压时保护其发言空间。

夜晚查验优先级：

1. 发言矛盾者。
2. 摇摆投票者。
3. 高影响力未知身份。
4. 低信息安静位。

### 10.3 女巫策略

文件：

```text
ai-werewolf/backend/app/strategy/default_strategies/witch.yaml
```

核心目标：

```text
preserve_good_team_tempo_with_single_use_medicines
```

主要博弈设定：

1. 信息集：知道当前夜晚刀口和自己的药品状态。
2. 收益：最大化解药和毒药的轮次收益。
3. 均衡倾向：保守用药，直到公开狼面超过阈值。
4. 欺骗预算：低。
5. 协同需求：中。

关键行为参数：

1. `aggression: 0.42`
2. `trust_threshold: 0.64`
3. `suspicion_threshold: 0.74`
4. `reveal_threshold: 0.82`
5. `medicine_conservation: 0.78`

用药策略：

1. 首夜偏救。
2. 毒药只在狼面高时使用。
3. 后续优先救跳神或高信任目标。
4. 毒药目标优先选择查杀狼、攻击确认好人的玩家、操纵票型者。

### 10.4 平民策略

文件：

```text
ai-werewolf/backend/app/strategy/default_strategies/villager.yaml
```

核心目标：

```text
solve_from_public_information_and_absorb_pressure_for_power_roles
```

主要博弈设定：

1. 信息集：只有公开信息。
2. 收益：不伪造私有信息的前提下最大化正确投票。
3. 均衡倾向：积累证据后集中投票。
4. 欺骗预算：无。
5. 协同需求：中。

关键行为参数：

1. `aggression: 0.46`
2. `trust_threshold: 0.54`
3. `suspicion_threshold: 0.57`
4. `claim_skepticism: 0.66`
5. `anti_following: 0.72`

白天策略：

1. 不跳神职。
2. 同时给出一个怀疑对象和一个信任对象。
3. 要求跳身份玩家保持逻辑一致。
4. 比较发言和投票是否一致。

### 10.5 猎人策略

文件：

```text
ai-werewolf/backend/app/strategy/default_strategies/hunter.yaml
```

核心目标：

```text
preserve_shot_threat_and_trade_for_highest_wolf_equity
```

主要博弈设定：

1. 信息集：公开信息 + 自己猎人身份。
2. 收益：死前最大化威慑，死后最大化交换收益。
3. 均衡倾向：在压力位或残局前隐藏身份。
4. 欺骗预算：低。
5. 协同需求：中。

关键行为参数：

1. `aggression: 0.50`
2. `trust_threshold: 0.52`
3. `suspicion_threshold: 0.58`
4. `reveal_threshold: 0.76`
5. `deterrence: 0.82`

行为策略：

1. 不过早完整跳身份。
2. 对最高疑点施压。
3. 被攻击时用猎人威慑。
4. 死亡触发时开枪带走最高狼面。

## 11. 信息隔离与权限限制

核心文件：

```text
ai-werewolf/backend/app/game/context_projector.py
ai-werewolf/backend/app/harness/permission_hooks.py
```

本项目重点保证不同角色只看到自己应该看到的信息：

1. 平民不能看到任何夜晚信息。
2. 预言家只能看到自己的查验结果。
3. 女巫只能看到刀口和药品状态。
4. 狼人只能知道狼队友和狼队相关夜间信息。
5. 猎人只能知道自己的技能状态。

模型输出还会被权限钩子检查，防止出现：

1. 平民声称自己查验过别人。
2. 普通好人说出隐藏身份表。
3. 狼人公开说出狼队友。
4. 模型输出不存在玩家编号。
5. 夜间信息泄露到公开发言。

## 12. 前端页面工作

### 12.1 首页入口

核心文件：

```text
ai-werewolf/frontend/src/pages/Home.tsx
```

当前首页不再是旧的圆桌/调试面板为主，而是直接展示参考页面风格的 Replay Highlights。

顶部元素：

1. `AI GAME` 品牌文字。
2. 房间号 badge。
3. `开始游戏` 按钮。
4. `建房` 按钮。
5. `自动推进` 按钮。
6. 隐藏信息开关。

加载状态文字：

```text
MiMo-V2.5 正在推进实时比赛，阶段完成后会刷新玩家发言、投票和技能交互。
```

### 12.2 Replay Highlights 组件

核心文件：

```text
ai-werewolf/frontend/src/components/WerewolfReplayHighlights.tsx
```

当前组件包含：

1. `Replay Highlights` 标题。
2. `Advanced Werewolf / Werewolf / Who is Spy` tabs。
3. 6 名玩家左右分列展示。
4. 玩家头像。
5. 玩家编号。
6. 模型名展示。
7. 角色名展示。
8. 发言气泡。
9. 夜晚加密通信。
10. 中间昼夜图标。
11. 中间主持文本。
12. 中间过程文本列表。
13. 底部播放/暂停。
14. 底部重新播放。
15. 底部时间轴。

### 12.3 参考 whoisspy 页面观察结论

对 `https://whoisspy.ai/#/index` 中 `Replay Highlights` 下 `Werewolf` 动图的观察结论：

1. 它不是传统圆桌布局。
2. 它是左右各 3 名玩家的发言框布局。
3. 中间显示昼夜状态、主持人状态、流程提示。
4. 夜晚时玩家发言框显示加密通信。
5. 当前说话/行动玩家会有高亮和加载点。
6. 中间展示的是“发言、投票、阶段”等过程文字。
7. 中间不展示 Agent 的私有思考文字。
8. Replay 结束后应该停在最终状态，而不是无限循环。

### 12.4 使用的参考视觉资源

当前组件使用了参考站点同源风格的昼夜资源 URL：

```text
DAY_IMG
NIGHT_IMG
DAY_TO_NIGHT_GIF
NIGHT_TO_DAY_GIF
TIME_ICON
MODEL_ICONS
```

这些资源用于：

1. 昼夜静态图。
2. 昼夜切换 GIF。
3. 时间/阶段 icon。
4. 玩家头像。

### 12.5 游戏结束后停止动图

当前 `WerewolfReplayHighlights.tsx` 中已经包含：

```text
hasGameEnded
lastIndex
currentIndex
```

自动播放逻辑会在游戏结束后停在最后一帧：

1. 如果 `snapshot.status === "finished"`，判断游戏结束。
2. 如果事件中出现 `game_ended`，也判断游戏结束。
3. 结束后设置 `paused=true`。
4. 轮播到最后一帧后不再回到第一帧。
5. 用户仍可点击重新播放手动复盘。

### 12.6 中间区域去除思考文字

用户指出参考页面中间区域展示的是发言和投票文字，不是思考文字。

当前 `statusLinesFor()` 和 `eventStatusLine()` 已按事件流生成中间过程文字：

1. 阶段变化：`天黑请闭眼`、`狼人正在选择袭击目标...`、`玩家依次发言中...`
2. 发言事件：`1号发言：...`
3. 投票事件：`1号投票给 2号`
4. 狼人行动：`狼人选择袭击 4号`
5. 预言家查验：`预言家查验 3号`
6. 女巫用药：`女巫对 4号使用解药`
7. 放逐事件：`2号被公投放逐`
8. 游戏结束：`游戏结束`

也就是说，中间区域不再把 Agent 的私有决策摘要作为核心展示内容。

### 12.7 去重与重复字体问题

用户指出“中间字体是重复的”。

当前代码使用：

```text
appendUnique(lines, line)
```

来避免中间状态行重复追加。

同时 `statusLinesFor(snapshot, day, throughIndex)` 只读取当前帧之前的事件，避免未来事件提前展示和重复堆叠。

## 13. 前端 API 类型补充

核心文件：

```text
ai-werewolf/frontend/src/api/client.ts
```

`Player` 类型中补充了：

```ts
strategy_version?: string;
strategy?: Record<string, unknown>;
```

这允许前端接收后端返回的真实角色策略。

同时 `jsonFetch()` 增强了错误处理：

1. 无法连接后端时给出中文错误。
2. HTTP 非 2xx 时读取响应体。
3. 如果响应体中有 `detail`，优先展示 `detail`。

## 14. 后端快照增加策略信息

核心文件：

```text
ai-werewolf/backend/app/game/context_projector.py
```

`serialize_for_frontend()` 当前会：

1. 为每个玩家返回 `strategy_version`。
2. 在 `reveal_hidden=true` 时加载对应角色策略。
3. 将策略写入玩家 payload：

```python
payload["strategy"] = strategy
```

这样前端可以展示或使用实际运行策略，而不是写死角色文案。

## 15. 回放和报告

已有后端接口：

```text
GET /api/games/{game_id}/replay
GET /api/games/{game_id}/report
```

相关文件：

```text
ai-werewolf/backend/app/evaluator/replay_analyzer.py
ai-werewolf/backend/app/evaluator/report_generator.py
```

支持：

1. 事件回放导出。
2. Markdown 复盘报告。
3. Agent traces 展示。
4. 发言、投票、死亡、胜负原因记录。

## 16. 自我进化机制

自我进化相关目录：

```text
ai-werewolf/backend/app/evolution/
```

已有能力：

1. 运行 tournament。
2. 统计策略表现。
3. 生成候选策略版本。
4. A/B test baseline 与 candidate。
5. 生成 `v1_*` 策略版本目录。
6. 记录 metadata。
7. 支持 leaderboard。

相关接口：

```text
POST /api/evolution/run
GET /api/evolution/versions
GET /api/leaderboard
```

这部分满足“自我进化能力”的工程骨架。

## 17. 浏览器验证记录

本次会话中使用本地浏览器验证过：

```text
http://127.0.0.1:5173/
```

验证过的现象包括：

1. 页面可正常打开。
2. 首屏显示 `Replay Highlights`。
3. tabs 显示 `Advanced Werewolf`、`Werewolf`、`Who is Spy`。
4. 6 名玩家左右分列。
5. 点击“开始游戏”后，后端创建新游戏。
6. 夜晚阶段显示夜晚加密通信。
7. 中间显示主持阶段文本。
8. 玩家发言框会显示真实 Agent 发言。
9. 预言家可以报查验。
10. 狼人会夜晚选择刀人。
11. 女巫会根据刀口用药。
12. 中间状态可显示投票/技能/阶段文本。

其中一次浏览器验证观察到的白天发言包括：

```text
昨晚平安夜，没有死人，可能是女巫救了人或者狼人空刀。目前信息很少，大家先别急着下结论，多听听发言再投票。
P1说得对，平安夜信息少，大家先别急着站边。我建议多听听每个人的发言，看看有没有矛盾的地方再投票。
我是预言家，昨晚查验了P1，结果是狼人。平安夜信息少，但我的查验是确定的。建议今天先出P1，明天我继续查验其他人。
```

这说明发言链路已经不只是静态 UI，而是经过后端 Agent 流程生成。

## 18. 命令验证记录

本次会话中执行并通过过以下验证：

```powershell
npm.cmd run build
```

结果：

```text
vite build 成功
```

执行过：

```powershell
python -m pytest backend/tests -q
```

结果：

```text
24 passed
```

执行过：

```powershell
python -m ruff check backend/app backend/tests scripts
```

结果：

```text
All checks passed!
```

说明：

1. 本文档本身是 Markdown，不影响构建。
2. 最近一次用户只要求写文档，因此新增本文档后没有必要重新跑完整测试。

## 19. 本次会话启动过的服务

本次会话中曾启动或确认过：

```text
Backend: 127.0.0.1:8000
Frontend: 127.0.0.1:5173
```

后端启动命令形式：

```powershell
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

前端启动命令形式：

```powershell
npm run dev
```

## 20. 与参考页面的一致性进展

已经对齐的部分：

1. `Replay Highlights` 标题。
2. 三个 tabs。
3. 左右 6 玩家布局。
4. 中间昼夜图标。
5. 中间主持状态。
6. 发言气泡。
7. 夜晚加密通信。
8. 当前行动玩家高亮。
9. 底部播放控制。
10. 中间显示发言/投票/阶段过程。
11. 游戏结束后停止自动轮播。

仍可继续精调的部分：

1. 参考站点的细节动画节奏还可以进一步贴近。
2. 字体大小、间距、边框阴影可以继续像素级调整。
3. 移动端横向滚动和缩放策略可以进一步优化。
4. 当前源码中仍保留一些过去版本的 CSS 或辅助函数，可后续清理。
5. 如果最终要求模型名必须显示 `deepseek-v4-flash`，需要统一 `.env`、README、前端文案和后端默认值。

## 21. 当前已知注意点

### 21.1 模型名显示

本次会话中用户曾要求使用 `deepseek v4 flash`。当前代码支持通过环境变量配置模型，但前端当前文案显示为：

```text
MiMo-V2.5
```

相关文件：

```text
ai-werewolf/frontend/src/pages/Home.tsx
ai-werewolf/frontend/src/components/WerewolfReplayHighlights.tsx
ai-werewolf/backend/app/core/config.py
```

如果最终交付必须统一为 `deepseek-v4-flash`，建议后续做一次全局文案和默认配置统一。

### 21.2 参考页对齐仍有主观空间

当前已经从圆桌页转为参考页面的 Replay Highlights werewolf 风格，但如果要求“完全一致”，还需要进一步做：

1. 对照截图逐项调宽高。
2. 对齐玩家气泡比例。
3. 对齐中间图标尺寸和位置。
4. 对齐夜晚暗色层。
5. 对齐滚动条和文字截断方式。
6. 对齐播放速度。

### 21.3 CSS 残留

当前 `styles.css` 中仍可能保留之前版本的：

```text
agentDecisionFeed
agentStrategyStrip
旧圆桌布局相关 class
```

这些不一定影响页面，但后续可以清理，减少代码噪音。

### 21.4 文档与 README 配置

`README.md` 当前描述了 Xiaomi/MiMo 配置示例。若最终使用 DeepSeek，应同步更新：

1. `.env.example`
2. `README.md`
3. `docs/deployment.md`
4. 前端状态文案
5. 模型标签展示

## 22. 本次会话关键文件清单

### 后端

```text
ai-werewolf/backend/app/core/config.py
ai-werewolf/backend/app/core/llm_client.py
ai-werewolf/backend/app/game/state.py
ai-werewolf/backend/app/game/engine.py
ai-werewolf/backend/app/game/context_projector.py
ai-werewolf/backend/app/harness/agent_runner.py
ai-werewolf/backend/app/harness/discussion_formatter.py
ai-werewolf/backend/app/harness/player_agent.py
ai-werewolf/backend/app/harness/prompt_builder.py
ai-werewolf/backend/app/harness/role_agents.py
ai-werewolf/backend/app/harness/schema_validator.py
ai-werewolf/backend/app/harness/repair_loop.py
ai-werewolf/backend/app/harness/permission_hooks.py
ai-werewolf/backend/app/strategy/strategy_loader.py
ai-werewolf/backend/app/strategy/default_strategies/*.yaml
ai-werewolf/backend/app/strategy/versions/v0_baseline/*.yaml
```

### 前端

```text
ai-werewolf/frontend/src/pages/Home.tsx
ai-werewolf/frontend/src/components/WerewolfReplayHighlights.tsx
ai-werewolf/frontend/src/api/client.ts
ai-werewolf/frontend/src/stores/gameStore.ts
ai-werewolf/frontend/src/styles.css
```

### Prompt

```text
ai-werewolf/prompts/werewolf.md
ai-werewolf/prompts/seer.md
ai-werewolf/prompts/witch.md
ai-werewolf/prompts/villager.md
ai-werewolf/prompts/hunter.md
```

### 文档

```text
ai-werewolf/docs/session_work_log_2026-05-23.md
```

## 23. 建议的后续工作

如果继续推进，建议按优先级处理：

1. 统一模型名和供应商配置。
2. 清理未使用 CSS 和辅助函数。
3. 继续按参考页面做像素级视觉调整。
4. 在中间过程文字中进一步区分发言、投票、技能、死亡、胜负。
5. 给每个 Agent 增加可视化的“策略版本/演化记录”独立面板，但不要放在参考页中间区域。
6. 保存几局完整 replay 作为演示数据。
7. 增加端到端测试，自动点击开始游戏并断言出现发言/投票/游戏结束。
8. 将外部 API 调用失败时的 UI 错误做得更友好。
9. 增加“只用模拟 Agent”和“启用大模型 Agent”的开关，方便课堂演示。
10. 如果需要论文/课程报告，可基于本文档整理系统设计章节。

## 24. 总结

本次会话已经完成了一个围绕 AI 狼人杀的多 Agent 项目原型，并将其从普通规则模拟推进到了：

1. 每个玩家都是独立 Agent。
2. Agent 有独立 profile 和演化字段。
3. 讨论、发言、投票、技能事件会格式化进入下一轮输入。
4. 支持外部 OpenAI-compatible 大模型 API。
5. 不同角色具有明确博弈策略。
6. 前端使用参考网站 `Replay Highlights -> Werewolf` 风格。
7. 页面能展示玩家发言、投票、技能、昼夜切换和游戏进程。
8. 游戏结束后 replay 自动停止。
9. 中间区域逐步调整为过程文字，不展示私有思考。
10. 已通过构建、测试、lint 和浏览器验证。

该项目目前已经具备课程作业展示所需的主要工程骨架和可演示功能。
