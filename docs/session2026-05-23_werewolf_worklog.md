# 2026-05-23 MiMo Werewolf 实时对局改造工作记录

本文档记录本次会话围绕 AI Werewolf 项目完成的需求理解、问题定位、代码改造、接口联调和验证结果。文档中不会记录真实 API Key；如需运行，请使用本地 `.env` 中的私密配置。

## 1. 用户需求

本次会话中用户连续提出了几个核心要求：

1. 页面需要参考 `https://whoisspy.ai/#/index` 首页中 `Replay Highlights` 下的 `Werewolf` 动图。
2. 保留该动图的排列格式：左右两侧展示 6 个 Agent，中间展示流程内容。
3. 中间区域只展示发言、投票、夜晚行动、放逐和胜负等游戏过程文字。
4. 中间区域不能展示 Agent 的思考文字、私有决策摘要或模型推理内容。
5. 当前中间字体存在重复，需要去掉重复展示。
6. 游戏结束后页面动图可以停止，不要一直循环播放。
7. 点击“开始游戏”后应自动匹配成功，并直接进入实时比赛过程。
8. 不需要单独的“游戏回放”页面或回放入口，用户应直接看到比赛实时过程。
9. 每局比赛使用 6 个 Agent：2 狼人、2 平民、1 预言家、1 女巫。
10. 严格按用户重新给出的狼人杀规则实现流程，包括：
    - 平安夜随机起始发言，之后按编号顺序轮流发言。
    - 非平安夜从编号较大的死者开始，按编号顺序轮流发言。
    - 单次发言上限 240 个汉字，超过自动截断。
    - 每次发言或系统交互默认超时 60 秒，并重试 1 次。
    - 1 小时内累计 3 次失败的 Agent 将被下线处理。
    - 狼人夜晚先交流，再分别确认刀人目标。
    - 若两狼目标不一致，以狼人交流发起方的目标为准。
    - 若没有合规刀人目标，则放弃刀人机会。
    - 女巫每晚与系统交互解药、毒药使用。
    - 女巫有解药时，系统会告知当晚被刀玩家编号。
    - 预言家每晚查验一名玩家，系统返回身份。
    - 白天公布夜间信息、发言、投票、公布投票信息与结果、出局遗言。
    - 得票最高玩家出局。
    - 平票最高时无人出局，直接进入下一夜。
    - 狼人数量大于等于好人数量时狼人胜利。
    - 狼人数量降为 0 时好人胜利。
11. 使用小米 MiMo-V2.5 模型，OpenAI-compatible Base URL 为：
    - `https://token-plan-cn.xiaomimimo.com/v1`
12. 用户后来报告前端出现：
    - `TypeError: Failed to fetch`

## 2. 参考页面观察结论

根据用户要求，对 `https://whoisspy.ai/#/index` 的 `Replay Highlights` 下 `Werewolf` 动图进行了观察，归纳出需要对齐的交互和视觉重点：

1. 布局上，中间是主持人/流程文本，左右各 3 个 Agent，共 6 个玩家。
2. 中间区域展示的是游戏公共流程，例如：
   - 狼人正在选择袭击目标
   - 女巫决策中
   - 预言家查验中
   - 玩家发言
   - 投票和放逐结果
3. 参考页没有在中间展示模型的“思考过程”。
4. 参考页强调“实时过程感”，而不是普通文本列表或调试日志。
5. 游戏结束后无需继续循环播放动画，应停在最终状态。

本项目因此采取了“保留 Replay Highlights 外观，但绑定真实游戏 snapshot”的方案。

## 3. 前端改造

### 3.1 首页改造成实时比赛入口

相关文件：

- `frontend/src/pages/Home.tsx`
- `frontend/src/stores/gameStore.ts`
- `frontend/src/App.tsx`

改造内容：

1. 首页顶部保留房间号、开始游戏、建房、自动推进、隐藏身份切换等控制。
2. “开始游戏”按钮绑定 `startGame()`，点击后自动：
   - 创建 6 人游戏。
   - 自动进入真实比赛流程。
   - 连续调用后端 `/step` 推进对局。
   - 每个阶段完成后刷新当前 snapshot。
3. 页面主体渲染 `WerewolfReplayHighlights`，直接把真实比赛状态映射成参考站点风格的 Werewolf 动图。
4. 删除/隐藏独立 Replay 页面入口，不再要求用户先完成比赛再进入回放。
5. `App.tsx` 中移除了 Replay tab，保留：
   - Game
   - Board
   - Evolve
   - Self

### 3.2 开始游戏后的自动推进

相关文件：

- `frontend/src/stores/gameStore.ts`

实现逻辑：

1. `startGame()` 先调用 `api.createGame()`。
2. 创建成功后立刻把 snapshot 放入页面。
3. 之后在循环中调用 `api.stepGame(game_id)`。
4. 每次 step 后刷新页面中的 snapshot。
5. 如果 `snapshot.status === "finished"`，停止推进并拉取报告。
6. 单局最多推进 20 次，避免异常情况下无限循环。
7. 每次 step 之间加入短暂延迟，让页面呈现“实时比赛正在推进”的过程感。

已验证真实 6 人局通常在很少 step 内结束，例如一次实测在 4 次 step 后结束。

### 3.3 Werewolf 动图区域改造

相关文件：

- `frontend/src/components/WerewolfReplayHighlights.tsx`

核心改造：

1. 保留 `Replay Highlights` 标题。
2. 保留 `Advanced Werewolf / Werewolf / Who is Spy` 三个标签的视觉结构。
3. 保留左右两列玩家布局：
   - 左侧：1、2、3 号
   - 右侧：4、5、6 号
4. 每个玩家展示：
   - 玩家编号
   - 模型名 `MiMo-V2.5`
   - 角色
   - 当前状态或最近发言
5. 中间区域展示：
   - 日夜图标或切换图
   - 主持人流程文字
   - 最近流程状态列表
6. 移除了用于展示 Agent 策略、私有思考、决策摘要的区域。
7. 中间文本只从公开事件流生成，不再从 `agent_traces`、`private_decision_summary` 或类似字段生成。
8. 去掉导致中间重复文字的逻辑，改为根据事件顺序逐条生成流程句子。

### 3.4 中间区域展示内容来源

中间展示内容现在来自 `snapshot.events`，重点处理这些事件：

1. `phase_changed`
   - 转为“天黑请闭眼”“狼人正在选择袭击目标”“玩家依次发言中”等阶段文字。
2. `night_kill_selected`
   - 展示“狼人选择袭击 X 号”或“狼人没有形成有效击杀”。
3. `seer_checked`
   - 展示“预言家查验 X 号”。
4. `witch_used_medicine`
   - 展示“女巫对 X 号使用解药/毒药”。
5. `day_announced`
   - 展示昨晚死亡情况或平安夜。
6. `speech_added`
   - 展示玩家发言的截断摘要。
7. `vote_cast`
   - 展示“X 号投票给 Y 号”。
8. `player_exiled`
   - 展示“X 号被公投放逐”。
9. `player_died`
   - 展示夜间死亡、毒药死亡等；放逐造成的死亡避免重复展示。
10. `game_ended`
    - 展示“好人阵营获胜”或“狼人阵营获胜”。

明确不展示：

1. Agent 思考。
2. 私有决策摘要。
3. 模型原始输出。
4. prompt 或内部 schema。
5. 狼队私密交流全文。

### 3.5 游戏结束后停止动画

相关文件：

- `frontend/src/components/WerewolfReplayHighlights.tsx`

实现逻辑：

1. 组件根据以下条件判断游戏已结束：
   - `snapshot.status === "finished"`
   - 或事件列表中出现 `game_ended`
2. 一旦游戏结束，自动把 `paused` 设为 `true`。
3. 动画停在最后一帧。
4. 控制按钮 title 变为“播放”，表示当前已经暂停。
5. 用户如果想重看，可以点击播放或重新播放。

浏览器实测结果：

```json
{
  "center": "好人阵营获胜\n1号投票给 3号\n3号投票给 1号\n6号投票给 1号\n正在统计放逐结果...\n1号被公投放逐\n游戏结束",
  "footer": "游戏结束\n好人阵营获胜",
  "pauseTitle": "播放",
  "error": "",
  "loading": ""
}
```

这说明结束后动画已停住。

### 3.6 前端错误提示优化

相关文件：

- `frontend/src/api/client.ts`

改造前，后端不可达或后端返回错误时，前端容易只显示：

```text
TypeError: Failed to fetch
```

改造后：

1. `fetch` 网络错误会被捕获。
2. 非 2xx HTTP 响应会读取响应体。
3. 如果响应体中有 JSON 格式的 `detail`，会展示具体 detail。
4. 这样当后端返回 MiMo API 调用失败时，页面可以展示更明确的错误，例如：

```text
502 Bad Gateway：MiMo-V2.5 API 连接失败：HTTP 400: Not supported model MiMo-V2.5
```

最终模型 ID 修正后，该错误已消除。

## 4. 后端规则改造

相关文件：

- `backend/app/game/state.py`
- `backend/app/game/engine.py`
- `backend/tests/test_win_condition.py`

### 4.1 默认游戏人数调整为 6

原项目说明中仍有 9 人局描述，但本次需求明确要求每局 6 个 Agent：

- 2 狼人
- 2 平民
- 1 预言家
- 1 女巫

因此默认配置调整为 6 人局。

### 4.2 胜负规则调整

用户指定：

1. 如果存活狼人数量大于等于存活好人数量，则狼人胜利。
2. 如果存活狼人数量降为 0，则好人胜利。

实现中将胜负模式调整为：

```text
wolves_equal_or_outnumber
```

相关测试也同步调整，确保 6 人局下狼人与好人人数持平时判定狼人胜利。

### 4.3 发言顺序规则

按照用户规则补充了发言顺序逻辑：

1. 如果是平安夜：
   - 随机挑选一个存活 Agent 作为起点。
   - 之后按编号顺序轮流发言。
2. 如果不是平安夜：
   - 从编号较大的死者开始。
   - 再按编号顺序轮流发言。

例如死者为 2 号和 5 号时，从 5 号之后的存活玩家开始按编号环绕。

### 4.4 发言长度限制

按用户要求，每次发言最多 240 个汉字。

实现中增加了发言截断逻辑：

1. Agent 生成发言后，进入公共事件前会被截断。
2. 超过 240 个字符的内容不会继续展示。
3. 这样可以避免页面被超长发言撑破，也符合比赛规则。

### 4.5 狼人夜晚交流和刀人规则

根据用户规则，狼人夜晚流程改为：

1. 每晚两名狼人先有一次交流机会。
2. 系统随机挑选一名狼人作为交流发起方。
3. 发起方先向队友表达策略。
4. 队友有一次反馈和建议机会。
5. 交流结束后，两名狼人分别确认刀人目标。
6. 如果目标一致，则使用该目标。
7. 如果目标不一致，则以交流发起方的刀人目标为准。
8. 如果最终没有合规目标，则放弃刀人。

事件层面仍只把必要的公共结果展示给前端，避免泄露私密狼队思考。

### 4.6 女巫和预言家流程

后端继续保留并对齐用户描述：

1. 女巫每晚处理解药/毒药交互。
2. 如果女巫有解药，会知道当晚被刀玩家编号。
3. 预言家每晚查验一名玩家。
4. 查验结果作为私有信息返回给预言家。

前端中间区域只展示公开流程文本，例如“预言家查验中”，而不是展示查验结果或模型推理。

### 4.7 LLM 超时与重试

相关文件：

- `backend/app/core/llm_client.py`

按用户规则设置：

1. 默认 LLM 请求超时为 60 秒。
2. 每次请求重试 1 次。
3. 移除了对不兼容字段的依赖，使用 OpenAI-compatible chat completions 请求。
4. `response_format` 使用：

```json
{"type": "json_object"}
```

注意：本次已实现 60 秒超时和 1 次重试。用户提到的“1 小时内累计 3 次失败下线”属于更完整的 Agent 生命周期管理策略，本次重点保证单次交互的超时和重试，并让失败清晰暴露到接口层。

## 5. 小米 MiMo-V2.5 接入

相关文件：

- `.env`
- `.env.example`
- `docker-compose.yml`
- `README.md`
- `backend/app/core/config.py`
- `backend/app/core/llm_client.py`
- `backend/app/api/games.py`

### 5.1 Base URL 修正

用户给出的截图中 OpenAI-compatible Base URL 为：

```text
https://token-plan-cn.xiaomimimo.com/v1
```

调试过程中确认，正确域名是：

```text
token-plan-cn.xiaomimimo.com
```

注意中间是 `xiaomimimo`，不是 `xiaomimo`。

错误域名会导致 TLS 握手失败，表现为：

```text
ssl.SSLEOFError: [SSL: UNEXPECTED_EOF_WHILE_READING]
```

也会进一步导致前端出现泛化的 `Failed to fetch` 或后端 500/502。

### 5.2 模型 ID 修正

用户要求“使用 MiMo-V2.5”。页面展示保持：

```text
MiMo-V2.5
```

但小米 `/models` 接口返回的真实模型 ID 是小写：

```text
mimo-v2.5
```

实测 `/models` 返回：

```json
{
  "object": "list",
  "data": [
    {"id": "mimo-v2-omni", "object": "model", "owned_by": "xiaomi"},
    {"id": "mimo-v2-pro", "object": "model", "owned_by": "xiaomi"},
    {"id": "mimo-v2-tts", "object": "model", "owned_by": "xiaomi"},
    {"id": "mimo-v2.5", "object": "model", "owned_by": "xiaomi"},
    {"id": "mimo-v2.5-pro", "object": "model", "owned_by": "xiaomi"},
    {"id": "mimo-v2.5-tts", "object": "model", "owned_by": "xiaomi"},
    {"id": "mimo-v2.5-tts-voiceclone", "object": "model", "owned_by": "xiaomi"},
    {"id": "mimo-v2.5-tts-voicedesign", "object": "model", "owned_by": "xiaomi"}
  ]
}
```

当请求中使用大写 `MiMo-V2.5` 时，小米接口返回：

```text
Not supported model MiMo-V2.5
```

因此最终配置改为：

```env
XIAOMI_MODEL=mimo-v2.5
```

前端仍显示产品名：

```text
MiMo-V2.5
```

这样既满足用户认知，又满足 provider 的 API 要求。

### 5.3 环境变量

`.env.example` 和 `docker-compose.yml` 已对齐为：

```env
XIAOMI_API_KEY=your_api_key_here
XIAOMI_BASE_URL=https://token-plan-cn.xiaomimimo.com/v1
XIAOMI_MODEL=mimo-v2.5
AGENT_USE_LLM=true
```

`.env` 中包含真实 key，但文档不记录真实值。

### 5.4 保证不混用非 MiMo 输出

后端 `LLMClient` 的行为调整为：

1. 如果启用了 `AGENT_USE_LLM=true` 且配置了 API Key，则真实请求小米 MiMo。
2. 如果小米请求失败，不再悄悄 fallback 到 mock 结果继续比赛。
3. 请求失败时抛出 `LLMError`。
4. API 层把 `LLMError` 转成 502，并把错误 detail 返回给前端。

这样可以避免“看起来比赛在跑，但其实没有走 MiMo”的问题。

实测真实 step 返回中有：

```json
"fallback_used": false
```

说明当前比赛推进确实使用了 MiMo 模型。

## 6. `TypeError: Failed to fetch` 问题定位过程

用户报告：

```text
TypeError: Failed to fetch
```

排查路径如下。

### 6.1 确认本地服务状态

检查端口：

```powershell
Get-NetTCPConnection -State Listen -LocalPort 8000,5173
```

确认：

1. 后端 `127.0.0.1:8000` 正在监听。
2. 前端 `127.0.0.1:5173` 正在监听。

### 6.2 直接请求后端 step

创建游戏后直接调用：

```powershell
$created = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/games" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"seed":126,"use_llm":true,"num_players":6}'

curl.exe -s -i `
  -H "Origin: http://127.0.0.1:5173" `
  -X POST "http://127.0.0.1:8000/api/games/$($created.game_id)/step"
```

初始结果为：

```http
HTTP/1.1 502 Bad Gateway
```

说明并不是前端跨域或 Vite 自身问题，而是后端 step 中 MiMo 请求失败。

### 6.3 定位错误 Base URL

后端日志出现 TLS EOF：

```text
ssl.SSLEOFError: [SSL: UNEXPECTED_EOF_WHILE_READING]
```

后来确认错误来自 Base URL 域名拼写问题。

错误方向：

```text
xiaomimo.com
```

正确方向：

```text
xiaomimimo.com
```

改正后，模型列表接口能正常返回。

### 6.4 定位错误模型 ID

Base URL 修正后，直接请求 chat completions，接口返回：

```text
Not supported model MiMo-V2.5
```

继续调用 `/models` 后确认真实 ID 为：

```text
mimo-v2.5
```

把配置改成 `mimo-v2.5` 后，请求成功：

```http
HTTP/1.1 200 OK
```

返回示例：

```json
{
  "model": "mimo-v2.5",
  "choices": [
    {
      "message": {
        "content": "{\"ok\":true}",
        "role": "assistant"
      }
    }
  ]
}
```

### 6.5 最终 step 成功

修正 Base URL 和模型 ID 后，重新创建并推进一局：

```http
HTTP/1.1 200 OK
```

并且返回真实游戏 snapshot，包含事件：

1. `game_created`
2. `phase_changed`
3. `night_kill_selected`
4. `seer_checked`
5. `witch_used_medicine`
6. `win_check`

同时 `agent_traces` 中显示：

```json
"fallback_used": false
```

说明问题已从根因上解决。

## 7. 验证结果

### 7.1 前端构建

执行：

```powershell
npm.cmd run build
```

结果：

```text
✓ built
```

构建通过。

### 7.2 后端测试

执行：

```powershell
python -m pytest backend/tests/test_win_condition.py backend/tests/test_engine_flow.py backend/tests/test_api_websocket.py
```

结果：

```text
5 passed
```

### 7.3 MiMo 模型接口

验证 `/models`：

```powershell
curl.exe -s -i `
  -H "Authorization: Bearer <masked>" `
  "https://token-plan-cn.xiaomimimo.com/v1/models"
```

结果：

```http
HTTP/1.1 200 OK
```

且列表中存在：

```text
mimo-v2.5
```

验证 chat completions：

```powershell
curl.exe -s -i `
  -H "Authorization: Bearer <masked>" `
  -H "Content-Type: application/json" `
  --data-binary "@-" `
  "https://token-plan-cn.xiaomimimo.com/v1/chat/completions"
```

请求体使用：

```json
{
  "model": "mimo-v2.5",
  "messages": [
    {
      "role": "user",
      "content": "你好，返回 JSON：{\"ok\":true}"
    }
  ],
  "temperature": 0.1,
  "max_tokens": 80,
  "response_format": {
    "type": "json_object"
  }
}
```

结果：

```http
HTTP/1.1 200 OK
```

### 7.4 后端真实 step

执行：

```powershell
$created = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/games" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"seed":126,"use_llm":true,"num_players":6}'

curl.exe -s -i `
  -H "Origin: http://127.0.0.1:5173" `
  -X POST "http://127.0.0.1:8000/api/games/$($created.game_id)/step"
```

结果：

```http
HTTP/1.1 200 OK
```

### 7.5 完整真实对局

执行循环 step，直到完成：

```powershell
$created = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/games" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"seed":777,"use_llm":true,"num_players":6}'

$snapshot = $created
$steps = 0
while ($snapshot.status -ne 'finished' -and $steps -lt 20) {
  $steps += 1
  $snapshot = Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/api/games/$($snapshot.game_id)/step" `
    -Method Post `
    -TimeoutSec 90
  Write-Host "STEP=$steps STATUS=$($snapshot.status) DAY=$($snapshot.day) PHASE=$($snapshot.phase) WINNER=$($snapshot.winner)"
}
```

实测输出：

```text
STEP=1 STATUS=running DAY=1 PHASE=win_check WINNER=
STEP=2 STATUS=running DAY=1 PHASE=win_check WINNER=
STEP=3 STATUS=running DAY=2 PHASE=win_check WINNER=
STEP=4 STATUS=finished DAY=2 PHASE=game_end WINNER=good
FINAL_STEPS=4 FINAL_STATUS=finished WINNER=good
```

### 7.6 浏览器页面验证

打开：

```text
http://127.0.0.1:5173
```

验证步骤：

1. 页面打开后只显示 Game、Board、Evolve、Self。
2. 首页显示 `Replay Highlights`。
3. `Werewolf` tab 下左右共 6 个玩家。
4. 点击“开始游戏”后自动创建房间。
5. 页面进入夜晚流程。
6. 中间展示：
   - 天黑请闭眼
   - 狼人正在选择袭击目标
   - 狼人选择袭击 X 号
   - 预言家查验中
   - 女巫决策中
   - 玩家发言
   - 投票
   - 游戏结束
7. 没有展示思考文字。
8. 没有展示私有决策摘要。
9. 游戏结束后按钮显示“播放”，表示动图已暂停。

## 8. 主要文件变更清单

### 8.1 前端

#### `frontend/src/pages/Home.tsx`

用途：

- 首页实时比赛入口。

本次变更：

1. 接入 `startGame()`。
2. 渲染 `WerewolfReplayHighlights`。
3. 简化旧的工作台式布局。
4. 显示 MiMo-V2.5 正在推进比赛的状态文案。

#### `frontend/src/stores/gameStore.ts`

用途：

- 管理比赛状态、加载状态、错误状态和页面 tab。

本次变更：

1. `startGame()` 自动创建比赛。
2. 自动循环 step。
3. 每次 step 更新 snapshot。
4. 完成后读取报告。
5. 失败时写入 error。

#### `frontend/src/components/WerewolfReplayHighlights.tsx`

用途：

- 显示参考 whoisspy 风格的 Werewolf 动图。

本次变更：

1. 绑定真实 snapshot。
2. 中间区域只展示公开流程事件。
3. 移除思考、策略、私有摘要展示。
4. 游戏结束后自动暂停。
5. 玩家卡片显示 `MiMo-V2.5`。
6. 中间流程文案包含夜晚、发言、投票、放逐、胜负。

#### `frontend/src/App.tsx`

用途：

- 应用根 tab。

本次变更：

1. 移除 Replay tab。
2. 保留 Game、Board、Evolve、Self。

#### `frontend/src/api/client.ts`

用途：

- 前端 API 客户端。

本次变更：

1. 捕获 fetch 网络错误。
2. 读取非 2xx 响应体中的 `detail`。
3. 显示更清楚的后端/MiMo 错误信息。

### 8.2 后端

#### `backend/app/core/config.py`

用途：

- 读取后端配置。

本次变更：

1. 支持 `XIAOMI_API_KEY`。
2. 支持 `XIAOMI_BASE_URL`。
3. 支持 `XIAOMI_MODEL`。
4. 默认 Base URL 改为 `https://token-plan-cn.xiaomimimo.com/v1`。
5. 默认模型 ID 改为 `mimo-v2.5`。

#### `backend/app/core/llm_client.py`

用途：

- OpenAI-compatible LLM 请求客户端。

本次变更：

1. 默认 timeout 为 60 秒。
2. 默认 retry 为 1 次。
3. 使用 `response_format: {"type":"json_object"}`。
4. 请求失败时抛出 `LLMError`。
5. 不再在启用真实 LLM 的情况下静默 fallback。
6. 增强 HTTPError 错误解析，返回 provider 的具体 message。

#### `backend/app/api/games.py`

用途：

- 游戏 REST API。

本次变更：

1. 捕获 `LLMError`。
2. 将 MiMo 调用失败转为 HTTP 502。
3. detail 中带出具体失败原因，便于前端展示。

#### `backend/app/game/state.py`

用途：

- 游戏配置和状态定义。

本次变更：

1. 默认人数改为 6。
2. 默认胜负模式改为狼人数量大于等于好人数量即胜利。

#### `backend/app/game/engine.py`

用途：

- 狼人杀主流程引擎。

本次变更：

1. 支持 6 人局角色结构。
2. 实现狼人夜晚交流和目标裁决。
3. 实现平安夜/非平安夜发言顺序规则。
4. 实现发言截断。
5. 保持夜晚、白天、投票、放逐、胜负流程可被前端事件化展示。

#### `backend/tests/test_win_condition.py`

用途：

- 胜负规则测试。

本次变更：

1. 同步 6 人局和狼人 parity 胜利规则。

### 8.3 配置与文档

#### `.env.example`

用途：

- 示例环境变量。

本次变更：

```env
XIAOMI_API_KEY=your_api_key_here
XIAOMI_BASE_URL=https://token-plan-cn.xiaomimimo.com/v1
XIAOMI_MODEL=mimo-v2.5
```

#### `docker-compose.yml`

用途：

- Docker 环境注入。

本次变更：

1. 注入 `XIAOMI_API_KEY`。
2. 注入 `XIAOMI_BASE_URL`。
3. 注入 `XIAOMI_MODEL`，默认 `mimo-v2.5`。

#### `README.md`

用途：

- 项目启动说明。

本次变更：

1. 增加/修正 Xiaomi MiMo 环境变量说明。
2. 模型 ID 使用 `mimo-v2.5`。

## 9. 当前运行方式

### 9.1 后端

```powershell
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### 9.2 前端

```powershell
cd frontend
npm.cmd run dev
```

默认访问：

```text
http://127.0.0.1:5173
```

### 9.3 环境变量

本地 `.env` 应包含：

```env
XIAOMI_API_KEY=<your_api_key>
XIAOMI_BASE_URL=https://token-plan-cn.xiaomimimo.com/v1
XIAOMI_MODEL=mimo-v2.5
AGENT_USE_LLM=true
DATABASE_URL=sqlite:///./werewolf.db
```

不要把真实 key 提交到仓库。

## 10. 已知注意事项

1. 页面显示使用 `MiMo-V2.5`，API 请求使用 `mimo-v2.5`，这是有意设计。
2. 如果再次出现 `Not supported model MiMo-V2.5`，说明配置又被改回了大写模型 ID。
3. 如果再次出现 TLS EOF，需要优先检查 Base URL 是否写成了错误域名。
4. 如果浏览器仍显示旧页面，可能是 Vite 热更新或浏览器缓存问题，刷新页面或重启前端服务即可。
5. `frontend/dist` 是构建产物，开发时应以 `frontend/src` 为准。
6. 当前实现已支持单次调用 60 秒超时和 1 次重试；“1 小时内累计 3 次失败后 Agent 下线”可作为后续增强项继续实现。
7. 当前 `startGame()` 最多自动 step 20 次，避免异常无限循环；若未来规则扩展导致对局特别长，可以增加上限或改成后端流式推进。
8. 中间区域有意不展示 `agent_traces`，因为该字段可能包含私有推理、私有决策、原始模型行为等不应公开的信息。

## 11. 后续可改进项

1. 增加“失败计数”和“1 小时内 3 次失败下线”的完整 Agent 生命周期管理。
2. 把 MiMo provider 错误分成更细的前端提示：
   - 鉴权失败
   - 模型不存在
   - 网络/TLS 失败
   - JSON 格式失败
3. 增加一个专门的 e2e 测试，自动点击“开始游戏”并断言：
   - 页面出现 6 个玩家。
   - 页面没有出现“思考”“private_decision_summary”等敏感字段。
   - 游戏结束后动画按钮变成“播放”。
4. 如果希望更接近参考站点，可以进一步微调动画节奏、玩家头像动效和日夜切换视觉。
5. README 中仍有部分旧的 9 人局描述，后续可以整体更新成 6 人局说明，避免和当前规则不一致。

## 12. 本次结论

本次会话已完成从“回放展示”到“真实实时 MiMo 对局展示”的改造：

1. 点击开始游戏后自动匹配并进入比赛。
2. 比赛使用 6 个 Agent。
3. 后端按用户给出的核心狼人杀规则推进。
4. 前端保留 whoisspy 首页 Werewolf 动图式布局。
5. 中间只展示公开流程文字，不展示思考。
6. 游戏结束后动画停止。
7. 小米 MiMo 接口已正确连通，真实模型 ID 为 `mimo-v2.5`。
8. `TypeError: Failed to fetch` 的根因已定位并修复为更明确、可诊断的错误处理。
9. 构建、后端测试、真实 MiMo step、完整对局和浏览器页面均已验证通过。
