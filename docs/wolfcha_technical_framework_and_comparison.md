# wolfcha 技术框架与 ai-werewolf 对比分析

生成日期：2026-05-24  
分析对象：

- `wolfcha`：GitHub 项目，一个面向真实用户体验的在线 AI 狼人杀产品。
- `ai-werewolf`：当前项目，一个偏工程化、多智能体、可复盘、可评测的狼人杀系统。

## 1. 总体结论

`wolfcha` 的核心价值不在于后端规则引擎有多“硬”，而在于它把 AI 狼人杀包装成了一个完整的在线产品：Next.js 全栈应用、流式对话、角色人设、语音播报、头像动效、积分/登录/支付/SEO/国际化，以及比较完整的狼人杀流程 UI。

相比之下，`ai-werewolf` 更像一个严肃的多智能体实验与评测平台：后端权威规则引擎、严格信息隔离、事件日志、可复盘、可测试、可进化。两者的强项并不重叠，正好互补：

- `wolfcha` 值得借鉴的是产品体验、角色沉浸感、前端流程编排、流式发言、语音与商业化能力。
- `ai-werewolf` 应继续保留自身优势：后端权威状态、确定性规则、ContextProjector 信息隔离、事件日志、回放和自动化测试。

如果把 `ai-werewolf` 往产品化方向推进，最值得优先吸收的是 `wolfcha` 的“表现层能力”，而不是照搬它的“客户端主导状态机”。

## 2. wolfcha 技术栈概览

| 层级 | wolfcha 使用方案 | 说明 |
| --- | --- | --- |
| 应用框架 | Next.js 16 App Router | 前后端一体，页面、API Route、SEO 和部署都集中在 Next 项目内 |
| UI 框架 | React 19、TypeScript | 使用函数组件、Hooks、Jotai 状态和类型系统组织游戏体验 |
| 样式与组件 | Tailwind CSS 4、Radix UI、Lucide、Phosphor Icons | 偏现代 Web 产品形态，组件丰富 |
| 状态管理 | Jotai + localStorage 持久化 | 游戏状态主要在浏览器侧维护，并带有恢复机制 |
| 游戏流程 | `GamePhase` 抽象类 + `PhaseManager` + 多个 Phase 类 | 将夜晚、白天发言、投票、警徽、猎人、白狼王等流程拆成阶段类 |
| 异步控制 | `AsyncFlowController` + `FlowToken` | 用 token 管理长流程、暂停、恢复、中断，避免旧异步任务污染新局 |
| LLM 调用 | 前端 `src/lib/llm.ts` + 后端 `/api/chat` 代理 | 支持多供应商、批量请求、流式响应、JSON 修复、重试 |
| Prompt 体系 | `prompt-utils.ts` + 各 Phase 内 prompt builder | 根据角色身份、公开局势、人设、记忆和当前阶段动态构造 prompt |
| 数据服务 | Supabase | 用户、积分、会话记录、活动额度、邀请码等 |
| 商业化 | Stripe | 支付链接和 webhook 补充积分 |
| 语音 | MiniMax TTS、音频队列、头像口型动画 | 强化沉浸式游戏体验 |
| 国际化与 SEO | `next-intl`、sitemap、结构化数据、多个内容页面 | 明显面向公开站点与自然流量 |
| 部署 | Dockerfile、Next 构建 | 项目倾向于云端部署，但存在少量配置一致性问题 |

## 3. wolfcha 目录结构与职责

`wolfcha` 的代码组织大致如下：

| 路径 | 职责 |
| --- | --- |
| `src/app` | Next.js 页面和 API Routes，包括游戏页面、SEO 页面、聊天、TTS、积分、支付、会话等接口 |
| `src/components` | UI 组件、游戏组件、分析组件、SEO 组件 |
| `src/game/core` | 游戏阶段抽象、阶段管理器、阶段接口类型 |
| `src/game/phases` | 具体游戏阶段实现，如夜晚、白天发言、投票、警徽、猎人、白狼王自爆 |
| `src/hooks` | 游戏主逻辑 Hook、对话管理 Hook、各阶段辅助 Hook |
| `src/lib` | 规则工具、LLM 客户端、Prompt 构造、角色生成、音频、Supabase、积分、Stripe 等基础能力 |
| `src/store` | Jotai 游戏状态机与持久化 |
| `src/types` | 游戏、数据库、角色、人设、模型等类型定义 |
| `src/i18n` | 国际化配置 |

整体上，它采用的是“前端产品主导 + API Routes 提供模型和商业服务”的架构，而不是传统的“后端权威游戏服务器”。

## 4. wolfcha 运行时架构

```mermaid
flowchart TD
    User["用户浏览器"] --> Page["Next.js Game Page"]
    Page --> Hook["useGameLogic"]
    Hook --> Store["Jotai gameStateAtom"]
    Store --> LocalStorage["localStorage 持久化"]
    Hook --> PhaseManager["PhaseManager"]
    PhaseManager --> Night["NightPhase"]
    PhaseManager --> Day["DaySpeechPhase"]
    PhaseManager --> Vote["VotePhase"]
    PhaseManager --> Badge["BadgePhase"]
    PhaseManager --> Hunter["HunterPhase"]
    PhaseManager --> WWK["WhiteWolfKingBoomPhase"]
    Night --> GameMaster["game-master.ts"]
    Day --> GameMaster
    Vote --> GameMaster
    GameMaster --> PromptUtils["prompt-utils.ts"]
    GameMaster --> LLMClient["src/lib/llm.ts"]
    LLMClient --> ChatAPI["/api/chat"]
    ChatAPI --> Providers["ZenMux / Dashscope / TokenDance / 自定义 Key"]
    Hook --> Dialogue["useDialogueManager"]
    Dialogue --> UI["发言气泡 / 打字机 / 头像"]
    Hook --> Audio["AudioManager / TTS"]
    Audio --> TTSAPI["/api/tts"]
    TTSAPI --> MiniMax["MiniMax TTS"]
    Hook --> SessionAPI["/api/game-sessions"]
    SessionAPI --> Supabase["Supabase"]
    Page --> CreditsAPI["积分 / 登录 / 支付 API"]
    CreditsAPI --> Supabase
    CreditsAPI --> Stripe["Stripe"]
```

这个架构的特点是：浏览器端掌握游戏主状态和阶段推进，服务端主要负责模型代理、鉴权、积分、TTS、支付和会话记录。

## 5. 游戏状态与阶段系统

### 5.1 GameState 类型

`src/types/game.ts` 定义了核心类型，包括：

- 角色：`Villager`、`Werewolf`、`Seer`、`Witch`、`Hunter`、`Guard`、`Idiot`、`WhiteWolfKing`。
- 阵营判断：`isWolfRole` 用于识别狼人阵营。
- 阶段：覆盖大厅、设置、夜晚、白天、警徽、PK、遗言、投票、警徽移交、猎人开枪、白狼王自爆、游戏结束等。
- 玩家：包含座位、角色、存活、是否人类、模型、角色人设、发言历史、投票历史、状态标记等。
- 人设：`AgentProfile`、`Persona`、`PlayerMind` 等，用来增强 AI 玩家一致性。
- 模型：支持 `zenmux`、`dashscope`、`tokendance` 等 provider。

`wolfcha` 对狼人杀规则的覆盖比普通 Demo 更完整，尤其是警徽、PK 发言、遗言、猎人、守卫、白狼王、白痴免疫等细节。

### 5.2 Jotai 状态机与本地恢复

`src/store/game-machine.ts` 是 `wolfcha` 的状态中心。它做了几件重要的事：

- 使用 Jotai atom 管理全局 `GameState`。
- 将游戏状态保存到 `localStorage`，key 类似 `wolfcha.game_state`。
- 持久化带版本号和 24 小时 TTL。
- 对发言阶段做节流保存，避免频繁写入。
- 区分“阶段动作完成”和“阶段动作未完成”的恢复策略。
- 如果上次停在危险的中间态，会回退到更安全的阶段恢复点。
- 定义合法阶段转移表，避免随意跳阶段。
- 提供 derived atoms，例如当前人类玩家、阶段描述、是否需要人类输入、是否可选玩家、当前动作类型等。

这是 `wolfcha` 很值得借鉴的点：它不是简单把整个状态塞进 localStorage，而是考虑了长流程中断后的恢复安全性。

### 5.3 Phase 抽象

`src/game/core/GamePhase.ts` 定义了统一阶段接口：

- `onEnter`：进入阶段时执行。
- `getPrompt`：生成阶段相关 prompt。
- `handleAction`：处理人类或 AI 动作。
- `onExit`：离开阶段时清理。

`src/game/core/PhaseManager.ts` 将阶段映射到具体类：

- `NightPhase`
- `DaySpeechPhase`
- `VotePhase`
- `BadgePhase`
- `HunterPhase`
- `WhiteWolfKingBoomPhase`

这种设计比把所有流程写进一个大函数更清晰。每个阶段既能复用公共 GameState，又能维护自己独有的规则和 prompt。

### 5.4 AsyncFlowController

`src/lib/game-flow-controller.ts` 实现了 `AsyncFlowController` 和 `FlowToken`：

- 新流程启动时创建 token。
- 重开、暂停、跳阶段时可以中断旧 token。
- 异步等待、随机延迟、AI 调用前后都会检查 token 是否仍然有效。
- 支持暂停和恢复。

这对 AI 游戏非常重要。因为模型调用、语音播放、用户操作、阶段跳转都可能交错发生。如果没有 token，旧请求返回后可能把新局状态覆盖掉。

## 6. 主要阶段实现

### 6.1 NightPhase

`NightPhase` 负责夜晚行动，包含：

- 守卫守护。
- 狼人刀人。
- 女巫救人或毒人。
- 预言家查验。
- 缺失角色时模拟延迟，让体验更自然。
- 对人类玩家等待输入，对 AI 玩家调用行动生成函数。
- 夜晚行动完成后进入后续白天或特殊流程。

夜晚 prompt 会包含角色私有信息，例如狼人队友、预言家验人记录、女巫药水状态、守卫历史等。

### 6.2 DaySpeechPhase

`DaySpeechPhase` 负责白天发言和若干衍生发言场景：

- 普通白天发言。
- 警上/警下发言。
- PK 发言。
- 遗言。
- 警长发言顺序选择。
- 夜间死亡公布后的发言。
- 猎人、白狼王等后续触发。

它会结合当天发言记录、历史投票、其他人对自己的提及、当前身份目标，为每个 AI 玩家生成“本轮说话角度”。这让 AI 发言不只是复述局势，而是更像一个坐在牌桌上的玩家。

### 6.3 VotePhase

`VotePhase` 负责投票，包括：

- AI 投票生成。
- 人类投票等待。
- 票型统计。
- 警长 1.5 票。
- 平票 PK。
- 白痴被放逐后的免疫。
- 投票详情写入消息流。
- 放逐后的猎人、胜负判定等衔接。

`tallyVotes` 等纯规则函数在 `game-master.ts` 中，阶段类负责流程编排。

### 6.4 BadgePhase

`BadgePhase` 负责警徽相关流程：

- 是否上警。
- 警徽投票。
- 警徽移交。

一个细节值得注意：警徽阶段会避免把尚未公布的夜间死亡信息泄露给 AI。这说明作者在产品型 prompt 中也注意到了信息边界。

### 6.5 HunterPhase 与 WhiteWolfKingBoomPhase

`HunterPhase` 处理猎人是否开枪，并且会读取猎人的遗言，从中提取射击倾向，让最终动作和之前发言更一致。

`WhiteWolfKingBoomPhase` 处理白狼王是否自爆以及带走目标。

这两个阶段体现了 `wolfcha` 对“发言和行动一致性”的重视。

## 7. AI 与 Prompt 系统

### 7.1 双层角色扮演

`wolfcha` 的 README 中强调“双层角色扮演”：

第一层：AI 扮演一个有性格、背景、说话习惯、行为倾向的虚拟玩家。  
第二层：这个虚拟玩家在游戏里抽到狼人杀身份，并基于身份目标行动。

这比“你是狼人，请发言”更自然。项目中通过以下结构支持：

- `AgentProfile`：玩家基本画像。
- `Persona`：人设、语气、行为风格。
- `PlayerMind`：隐藏沟通模式、推理习惯、风险偏好。
- 角色私有信息：身份、队友、技能状态、验人结果等。
- 公共局势：发言、投票、死亡、警徽、轮次、公告等。

### 7.2 Prompt 构造

`src/lib/prompt-utils.ts` 是 prompt 系统核心，负责：

- 构造公开游戏状态。
- 构造角色私有信息。
- 构造今日发言摘要。
- 构造玩家自身已说过的话。
- 构造历史日期摘要。
- 构造行动候选和阶段目标。
- 构造每个玩家的发言角度。
- 将稳定系统信息和动态局势拆分，以支持缓存。

其中比较有价值的是 `buildFocusAngle`。它会根据局势给不同玩家生成不同关注点，例如：

- 是否被别人点名。
- 是否靠近死亡玩家。
- 是否拥有警徽。
- 是否第一位或末位发言。
- 投票行为是否可疑。
- 是否应该回应已有指控。

这类设计能显著降低 AI 发言的同质化。

### 7.3 JSON 输出与修复

`wolfcha` 大量 AI 行动需要结构化 JSON，例如投票、夜间行动、警徽选择、猎人开枪等。

它的处理链路包括：

- 要求模型输出 JSON。
- `cleanLLMJson` 清理 markdown 代码块和 reasoning 痕迹。
- `ai-json-fixer` 修复不完整或格式错误的 JSON。
- `generateCompletionWithParseRetry` 解析失败后把错误返回给模型，要求重新输出严格 JSON。
- 对座位号和动作做二次校验。

这比直接 `JSON.parse` 稳定很多。

### 7.4 流式发言

`wolfcha` 支持 AI 发言流式输出：

- `generateAISpeechStream`
- `generateAISpeechSegments`
- `generateAISpeechSegmentsStream`
- `streaming-speech-parser.ts`

它可以边生成边展示，配合打字机、语音、头像口型动画，产品感更强。

相比之下，`ai-werewolf` 当前更偏“完整步骤返回和可记录”，如果要提升沉浸感，可以考虑在不破坏后端权威状态的前提下增加流式发言事件。

## 8. 模型调用与 API 代理

### 8.1 前端 LLM 客户端

`src/lib/llm.ts` 提供统一模型调用入口：

- `generateCompletion`
- `generateCompletionBatch`
- 流式请求。
- JSON 请求。
- 429、5xx 等错误重试。
- 去除 reasoning artifacts。
- 处理自定义 key 和登录鉴权头。

业务代码不直接调用第三方模型，而是调用本地抽象。

### 8.2 `/api/chat`

`src/app/api/chat/route.ts` 是后端模型代理，负责：

- 验证用户身份。
- 检查积分或自定义 key。
- 支持批量请求。
- 路由到不同 provider。
- 验证模型/provider 是否合法。
- 控制温度上限。
- 根据模型能力处理 `response_format`、reasoning、multipart prompt、cache control 等。
- 支持流式转发。

这让 `wolfcha` 可以同时支持平台自带模型额度和用户自带 API Key。

### 8.3 Prompt 缓存设计

`PromptResult` 支持：

- `system`
- `user`
- `systemParts`

`systemParts` 中部分内容可标记为 cacheable。随后通过 `buildCachedSystemMessageFromParts` 转成多段系统消息，给支持 prompt caching 的模型使用。

这对长局狼人杀很有意义，因为人设、规则、身份说明等稳定文本会反复出现。

## 9. 产品化能力

`wolfcha` 的产品化程度明显高于普通 AI 游戏 Demo。

### 9.1 Supabase

Supabase 被用于：

- 用户认证。
- 积分。
- 推荐/邀请码。
- 活动额度。
- Demo 配置。
- 兑换码。
- 赞助点击。
- 游戏会话记录。

`game-session-tracker.ts` 还会记录局内会话，并在页面关闭时通过 `sendBeacon` 尝试上报。

### 9.2 Stripe

项目有 Stripe payment link 和 webhook：

- 创建支付链接。
- 写入 metadata。
- webhook 回调后补充积分。

这是商业化产品常见结构。

### 9.3 TTS 与音频

`/api/tts` 使用 MiniMax TTS。前端 `AudioManager` 做了：

- 语音队列。
- 预加载。
- 缓存。
- 自动播放解锁。
- 失败兜底。

`TalkingAvatar` 根据当前说话状态做口型变化。虽然实现不一定复杂，但对沉浸感提升很明显。

### 9.4 SEO 与国际化

`wolfcha` 有：

- `next-intl`。
- sitemap。
- OpenGraph/Twitter metadata。
- JSON-LD 结构化数据。
- 角色、模型、攻略、功能等内容页面。

这说明它不是只给开发者看的项目，而是尝试获取真实用户访问。

## 10. 与 ai-werewolf 的架构对比

| 维度 | wolfcha | ai-werewolf | 结论 |
| --- | --- | --- | --- |
| 核心定位 | 在线 AI 狼人杀产品 | 多智能体狼人杀引擎与评测平台 | 一个偏产品体验，一个偏工程可信度 |
| 技术框架 | Next.js 全栈单体 | FastAPI 后端 + React/Vite 前端 | `ai-werewolf` 前后端边界更清晰 |
| 状态权威 | 浏览器 Jotai 状态为主 | 后端 `WerewolfEngine` 为权威 | `ai-werewolf` 更适合测试、复盘和多人扩展 |
| 规则执行 | 前端流程类 + 工具函数 | 后端确定性状态机 | `ai-werewolf` 的规则一致性更强 |
| 信息隔离 | prompt 构造时控制私有信息 | `ContextProjector` 显式投影并有测试 | `ai-werewolf` 在安全性上更强 |
| AI 组织 | 人设 + prompt + 模型代理 + 流式发言 | AgentRunner、SchemaValidator、RepairLoop、RoleAgent、WolfCoordinator | `ai-werewolf` 更像智能体实验框架 |
| 狼队协作 | prompt 中提供队友信息和局势 | `wolf_memory.py` 共享狼队记忆和投票计划 | `ai-werewolf` 的协作模型更系统 |
| 可复盘性 | 有游戏会话记录和分析 | 事件日志、trace、replay、evaluation | `ai-werewolf` 明显更强 |
| 自动化测试 | 未发现测试目录或测试脚本 | pytest 覆盖规则、隔离、回放、WebSocket、进化 | `ai-werewolf` 工程可靠性更高 |
| 用户体验 | 语音、头像、动效、SEO、支付、国际化 | 管理台/实验台体验为主 | `wolfcha` 产品完成度更高 |
| 商业化 | Supabase 积分 + Stripe | 暂无明显商业闭环 | 若要上线，`wolfcha` 值得参考 |
| 部署形态 | Next.js + API Routes | Docker Compose，后端/前端/Redis | `ai-werewolf` 更偏服务化 |

## 11. wolfcha 的主要亮点

### 11.1 产品闭环完整

`wolfcha` 不只是能跑一局狼人杀，还包含真实产品需要的很多边缘能力：

- 登录。
- 积分。
- 自定义 API Key。
- 支付。
- Demo 模式。
- 会话记录。
- SEO 页面。
- 国际化。
- 音频与头像动效。

这对 `ai-werewolf` 的产品化路线很有参考价值。

### 11.2 前端阶段编排细腻

`GamePhase`、`PhaseManager` 和各 Phase 类让复杂的狼人杀流程被拆开维护。特别是夜晚、警徽、投票、PK、猎人、白狼王这些阶段，如果全部堆在一个大函数里会非常难维护。

`ai-werewolf` 后端已经有清晰 phase，但前端 UI 也可以借鉴这种阶段组件化和阶段 hook 化思路。

### 11.3 异步流程控制成熟

`AsyncFlowController` + `FlowToken` 是非常实用的设计。AI 游戏天然有长异步：

- 模型生成。
- 语音播放。
- 用户操作等待。
- 阶段延迟。
- 暂停/恢复。
- 重开游戏。

如果旧异步返回后还能写状态，游戏会出现很隐蔽的错乱。`wolfcha` 这套 token 机制值得直接借鉴到 `ai-werewolf` 前端。

### 11.4 本地恢复机制考虑了中间态

`wolfcha` 的 localStorage 持久化不是简单保存，而是判断阶段动作是否完成，并为未完成动作设置 fallback 恢复阶段。

这点很适合 `ai-werewolf` 的前端：即使权威状态在后端，前端也可以保存 UI 层 checkpoint，比如当前视角、展开面板、已读消息、临时输入、当前动画进度等。

### 11.5 人设系统提升沉浸感

`wolfcha` 的 `Persona` 和 `PlayerMind` 能减少 AI 玩家“同一个模型换座位”的感觉。

它尤其强调：

- 玩家性格。
- 说话习惯。
- 背景。
- 隐藏沟通风格。
- 风险偏好。
- 记忆与身份目标。

`ai-werewolf` 已有 `PlayerAgentProfile`、strategy overlay 和 traces，可以把这类人设字段纳入策略层，让 agent 不只是“角色正确”，还“玩家稳定”。

### 11.6 发言体验强

流式发言、分段解析、打字机、TTS、头像动效共同构成了强产品体验。

`ai-werewolf` 当前更关注推理和评测。如果要面向用户展示，发言体验会是最容易提升观感的方向。

### 11.7 模型网关设计实用

`/api/chat` 把 provider 差异收敛起来，并且支持：

- 平台 key。
- 用户自定义 key。
- 积分检查。
- 批量请求。
- 流式请求。
- JSON 输出。
- provider 特性适配。

这比在业务代码里散落多个 SDK 调用更可维护。

### 11.8 局内信息处理有一些细节

例如：

- 警徽阶段避免泄露尚未公布的夜间死亡。
- 猎人开枪参考遗言倾向。
- 发言 prompt 包含自己之前说过的话，避免前后矛盾。
- 投票 prompt 包含历史票型和当前争议点。

这些局内一致性细节值得 `ai-werewolf` 的 prompt builder 吸收。

## 12. ai-werewolf 可以借鉴的具体方向

### P0：优先借鉴

1. 前端异步流程 token

   在前端 WebSocket、发言流、动画、自动推进中引入类似 `FlowToken` 的机制。重开游戏、切换回放、断线重连后，旧异步任务不得继续写 UI 状态。

2. UI 层 checkpoint

   保留后端权威状态不变，但给前端增加本地恢复：

   - 当前 game id。
   - 当前选中玩家。
   - 当前展开的事件。
   - 当前输入草稿。
   - 当前 replay 游标。
   - 已读消息位置。

3. 更丰富的 Agent 人设

   在 `PlayerAgentProfile` 基础上增加：

   - 说话风格。
   - 风险偏好。
   - 逻辑强度。
   - 攻击性。
   - 从众倾向。
   - 记忆偏好。
   - 发言长度偏好。

   然后让 PromptBuilder 和策略 overlay 使用这些字段。

4. 流式发言展示

   后端仍然生成权威事件，但可以新增 speech streaming 事件：

   - `speech_started`
   - `speech_delta`
   - `speech_completed`
   - `speech_committed`

   只有 `speech_committed` 进入权威日志，前面的 delta 只用于 UI。

5. 对局结束分析页

   `ai-werewolf` 已经有 evaluator 和 replay，适合做一个比 `wolfcha` 更强的复盘页：

   - 阵营胜负关键点。
   - 信息泄露检查。
   - 狼队协作质量。
   - 好人投票错误。
   - 每个 agent 的 fallback 次数。
   - 关键 turn 的 prompt/response trace。

### P1：中期借鉴

1. 模型网关

   把不同模型 provider、用户自定义 key、配额、重试、JSON 修复集中到统一后端 gateway，减少 agent runner 直接关心 provider 差异。

2. Prompt cache parts

   将稳定内容和动态内容拆开：

   - 稳定：规则、角色说明、人设、输出 schema。
   - 动态：当前局势、今日发言、最新投票、私有行动结果。

   这样未来接支持 prompt caching 的模型时成本更低。

3. TTS 和旁白

   给演示模式增加可选语音：

   - 上帝旁白。
   - 玩家发言语音。
   - 夜晚/白天转场音效。

   这不影响规则系统，但显著改善展示效果。

4. 自定义角色与模型选择

   `wolfcha` 支持自定义角色偏好和模型选择。`ai-werewolf` 可以在实验配置里支持：

   - 每个座位指定模型。
   - 每个座位指定策略版本。
   - 每个座位指定人设模板。
   - 每个座位指定是否启用 LLM 或 heuristic。

### P2：产品化时再考虑

1. Supabase 登录和积分。
2. Stripe 付费。
3. SEO 内容页。
4. 国际化。
5. 分享图和社交传播。
6. 访客 Demo 模式。

这些能力很重要，但只有当 `ai-werewolf` 准备公开上线时才值得投入。

## 13. 不建议直接照搬的地方

### 13.1 不建议把权威游戏状态放到前端

`wolfcha` 的浏览器状态机适合单人在线产品，但 `ai-werewolf` 的目标更偏可测试、可复盘、多 agent 实验。权威状态应该继续放在后端 `WerewolfEngine`。

否则会削弱：

- 确定性。
- 可回放性。
- 自动化测试能力。
- 信息隔离保证。
- 多客户端同步能力。

### 13.2 不建议削弱 ContextProjector

`ai-werewolf` 的 `ContextProjector` 是核心资产。它显式控制不同身份能看到什么，并且有测试覆盖。

`wolfcha` 的 prompt 也注意信息边界，但更多靠 prompt builder 约束。`ai-werewolf` 不应该退回到这种隐式方式。

### 13.3 不建议让主 Hook 继续膨胀

`wolfcha` 的 `useGameLogic.ts` 很强，但也很大，承担了启动、重开、阶段推进、人类输入、语音、状态、会话、分析等很多职责。

如果 `ai-werewolf` 借鉴前端体验，建议提前拆分：

- `useGameConnection`
- `useGameCommands`
- `useSpeechStream`
- `useReplayControls`
- `useAudioNarration`
- `useLocalCheckpoint`

### 13.4 不建议过早引入商业化依赖

Supabase、Stripe、积分、活动额度会增加大量产品复杂度。如果当前目标仍是引擎和实验平台，这些可以延后。

### 13.5 不建议在无测试情况下扩展复杂规则

`wolfcha` 未发现明显自动化测试。`ai-werewolf` 已有 pytest 覆盖，这是优势。引入警徽、白痴、白狼王、守卫等更复杂规则时，应先补后端规则测试和信息隔离测试。

## 14. 建议的落地路线

### 第一阶段：保留后端权威，增强前端体验

- 保持 `WerewolfEngine` 作为唯一权威状态。
- 前端增加本地 UI checkpoint。
- 增加异步 token，防止旧流式事件污染新状态。
- 将发言展示改成流式增量。
- 增加玩家头像、发言状态、当前说话人动效。

### 第二阶段：增强 Agent 人设和发言多样性

- 扩展 `PlayerAgentProfile`。
- 将人设字段纳入 PromptBuilder。
- 根据玩家历史 trace 更新风格倾向。
- 为不同 agent 生成不同发言长度、攻击性和推理方式。

### 第三阶段：做强复盘与评测页面

- 基于现有 event log 和 evaluator 生成可视化复盘。
- 展示每个关键节点的真实信息、可见信息和 agent 决策依据。
- 展示信息隔离检查结果。
- 展示狼队协作与好人投票质量。

### 第四阶段：产品化能力

- 统一模型网关。
- 用户自定义 key。
- Demo 模式。
- 语音。
- 分享页面。
- 登录和配额。

## 15. wolfcha 可能存在的技术债

1. 客户端权威状态限制了测试和复盘能力

   对在线单人体验足够，但如果要做严肃多人、可审计比赛或大规模 agent 评测，会比较吃力。

2. `useGameLogic.ts` 过重

   主 Hook 聚合了太多职责，后续维护成本可能上升。

3. 自动化测试不足

   当前未发现明显测试目录或测试脚本。复杂狼人杀流程仅靠手测风险较高。

4. Docker 与 Next 配置可能不一致

   `next.config.ts` 注释提到移除了 `output: "standalone"`，但 Dockerfile 仍有复制 `.next/standalone` 的逻辑，需要确认实际构建是否正常。

5. STT 功能暂不可用

   `/api/stt` 返回 410，说明语音识别暂时关闭。

6. 数据库类型可能滞后

   Stripe webhook 代码引用了 `payment_transactions`，但当前 `types/database.ts` 中没有明显看到对应表定义，需要确认 Supabase 类型是否未重新生成。

## 16. 关键文件参考

### wolfcha

| 文件 | 价值 |
| --- | --- |
| `package.json` | 查看整体技术栈和脚本 |
| `README.zh.md` | 项目定位、功能亮点、部署方式 |
| `src/types/game.ts` | 游戏核心类型、角色、阶段、玩家、人设 |
| `src/store/game-machine.ts` | Jotai 状态机、本地持久化、阶段转移 |
| `src/game/core/GamePhase.ts` | 阶段抽象 |
| `src/game/core/PhaseManager.ts` | 阶段到实现类的映射 |
| `src/game/phases/NightPhase.ts` | 夜晚行动流程和 prompt |
| `src/game/phases/DaySpeechPhase.ts` | 白天发言、遗言、PK 等流程 |
| `src/game/phases/VotePhase.ts` | 投票、PK、放逐、白痴免疫 |
| `src/game/phases/BadgePhase.ts` | 警徽流程 |
| `src/game/phases/HunterPhase.ts` | 猎人开枪 |
| `src/game/phases/WhiteWolfKingBoomPhase.ts` | 白狼王自爆 |
| `src/lib/game-master.ts` | 游戏规则工具和 AI 行动生成 |
| `src/lib/prompt-utils.ts` | prompt 构造核心 |
| `src/lib/llm.ts` | 前端 LLM 客户端 |
| `src/app/api/chat/route.ts` | 后端模型代理 |
| `src/lib/game-flow-controller.ts` | 异步流程 token、暂停、恢复、中断 |
| `src/lib/character-generator.ts` | AI 玩家人设生成 |
| `src/lib/streaming-speech-parser.ts` | 流式发言 JSON 解析 |
| `src/lib/audio-manager.ts` | TTS 音频队列和缓存 |
| `src/app/api/tts/route.ts` | MiniMax TTS API |
| `src/lib/game-session-tracker.ts` | 对局会话追踪 |

### ai-werewolf

| 文件 | 价值 |
| --- | --- |
| `README.md` | 项目定位和运行方式 |
| `ARCHITECTURE.md` | 当前系统架构说明 |
| `backend/app/game/engine.py` | 后端权威规则引擎 |
| `backend/app/game/context_projector.py` | 信息隔离核心 |
| `backend/app/harness/agent_runner.py` | agent 执行、修复、trace、LLM/heuristic 协调 |
| `backend/app/harness/wolf_memory.py` | 狼队共享记忆与协作 |
| `backend/app/harness/player_agent.py` | 玩家画像和策略 overlay |
| `backend/app/evaluator` | 对局评测 |
| `backend/app/evolution` | 策略演化与锦标赛 |
| `backend/tests/test_information_isolation.py` | 信息隔离测试 |
| `backend/tests/test_engine_flow.py` | 引擎流程测试 |
| `backend/tests/test_replay.py` | 回放测试 |
| `frontend/src/App.tsx` | 当前前端主入口和页面结构 |

## 17. 最后建议

`ai-werewolf` 最好的演进方向不是变成 `wolfcha`，而是吸收 `wolfcha` 的产品表达能力，同时保留自己的后端权威引擎和可评测能力。

一句话路线：

> 用 `ai-werewolf` 的后端可信系统做骨架，用 `wolfcha` 的沉浸式前端体验做外壳。

这样既能保持工程可靠性，也能让用户真正感受到 AI 狼人杀的乐趣。
