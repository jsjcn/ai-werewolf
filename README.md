# AI Werewolf Agent Team

A production-ready multi-agent hidden-role game system with deterministic rule engine, strict information isolation, role-specific LLM agents, replayable event logs, evaluation reports, self-evolving strategy versions, and self-evaluation before delivery.

## What Is Included

- Python/FastAPI backend with deterministic 9-player Werewolf rules.
- Strict `ContextProjector` information isolation for villagers, wolves, seer, witch, and hunter.
- Agent Harness with role prompts, strategy YAML, structured JSON actions, schema validation, repair loop, and fallback heuristics.
- Event-sourced match logs, replay export, Markdown reports, counterfactual replay, metrics, and leaderboard.
- Self-evolution loop that runs tournaments, mines bad cases, creates `v1_*` strategy versions, A/B tests, promotes or rolls back, and writes reports.
- React/Vite frontend for game observation, human action panel, replay, vote graph, belief graph, leaderboard, evolution dashboard, and self-evaluation view.
- Default UI/demo uses the 6-agent classroom ruleset from `狼人杀.docx`: 2 wolves, 2 villagers, 1 seer, 1 witch. The engine still supports the original 9-player ruleset with hunter for tests and extended demos.
- Each player is instantiated as a separate `PlayerAgentProfile`; after every discussion, vote, and skill event, the judge-style formatted `perceive/interact` message is attached to that agent's next input and saved in the replay.
- Docker Compose, tests, docs, and one-command scripts.

## Configure

```bash
cp .env.example .env
```

Fill `.env` with your local values. Never commit the real key.

```env
XIAOMI_API_KEY=your_api_key_here
XIAOMI_BASE_URL=https://token-plan-cn.xiaomimimo.com/v1
XIAOMI_MODEL=mimo-v2.5
AGENT_USE_LLM=false
```

With `AGENT_USE_LLM=false`, the project uses deterministic MockLLM/heuristic agents so tests and demos run offline. Set `AGENT_USE_LLM=true` only after the key is present locally.

PowerShell example for using the external model without writing the key to the repo:

```powershell
$env:XIAOMI_API_KEY="your_api_key_here"
$env:XIAOMI_BASE_URL="https://token-plan-cn.xiaomimimo.com/v1"
$env:XIAOMI_MODEL="mimo-v2.5"
$env:AGENT_USE_LLM="true"
python scripts/run_demo_game.py --players 6 --use-llm
```

## Run Locally

```bash
make install
make backend
make frontend
```

Backend: [http://localhost:8000](http://localhost:8000)  
Frontend: [http://localhost:5173](http://localhost:5173)

If `make` is not installed on Windows, run the equivalent commands directly:

```powershell
python -m pip install -r requirements.txt
uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
cd frontend; npm install; npm run dev
```

## Demo And Reports

```bash
make test
make demo
make evolve
make self-eval
```

Outputs:

- `match_logs/demo_game.json`
- `eval_reports/demo_report.md`
- `eval_reports/evolution_summary.md`
- `eval_reports/self_evaluation_report.md`
- `leaderboard.json`

## API

- `POST /api/games`
- `GET /api/games/{game_id}`
- `POST /api/games/{game_id}/start`
- `POST /api/games/{game_id}/step`
- `POST /api/games/{game_id}/auto-run`
- `POST /api/games/{game_id}/human-action`
- `GET /api/games/{game_id}/events`
- `GET /api/games/{game_id}/replay`
- `GET /api/games/{game_id}/report`
- `POST /api/evolution/run`
- `GET /api/evolution/versions`
- `GET /api/leaderboard`
- `POST /api/counterfactual`
- `GET /api/self-evaluation`
- `POST /api/self-evaluation/run`
- `WS /ws/games/{game_id}`

## Human-AI Mixed Game

Create a game with `human_player_ids` in `POST /api/games`, then submit public human moves through `/api/games/{game_id}/human-action`. The frontend includes a human action panel for the same flow.

## Docker

```bash
make docker-up
make docker-down
```

The compose stack contains backend, frontend, and Redis. SQLite is the default persistent database.
