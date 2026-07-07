# Architecture

The system follows a harness architecture:

```text
Game Engine
  -> Context Projector
  -> Agent Harness
  -> Schema Validator
  -> Permission Hooks
  -> Repair Loop / Fallback
  -> Rule Executor
  -> Event Store
  -> Belief Graph
  -> Evaluator
  -> BadCase Miner
  -> Strategy Evolver
  -> Tournament Runner
  -> Frontend UI
```

The rule engine is deterministic. LLM agents never decide legality or winner state. Each agent receives only a projected `Observation`.

