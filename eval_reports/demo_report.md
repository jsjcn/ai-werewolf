# AI Werewolf Game Report

## Summary
- Game ID: `c8390a55-2d9b-4f80-8f2d-ccbd623a23b5`
- Winner: `good`
- Reason: `all_wolves_dead`
- Rounds: `2`

## Key Deaths
- Day 1: P1 died by exile
- Day 2: P4 died by night_kill
- Day 2: P6 died by exile

## Key Speeches
- Day 1 P1: 昨晚平安夜，看来女巫救了人或者狼没刀中。目前没什么信息，大家先随意聊聊吧，注意观察后续发言和投票。
- Day 1 P2: 同意P1，平安夜说明女巫可能救了人或狼人没刀。目前信息少，大家先别急，后续看发言和投票找矛盾。
- Day 1 P3: 平安夜，大家先别急，多多观察。我暂时没有太多信息，但会留意大家的发言和投票。
- Day 1 P4: 平安夜，大家先观察后续发言和投票吧。
- Day 1 P5: 平安夜，信息少，先观察后续发言和投票，找矛盾点。
- Day 1 P6: 平安夜，看来女巫救了人或狼人没刀。目前信息很少，大家先保持冷静，后面根据发言和投票来找矛盾吧。
- Day 2 P2: 第一天P1无理由投我，大家怀疑他并放逐了他，现在看P1可能是狼。昨晚P4死了，很可能是狼人刀的好人。目前剩下4人，大家多发言找矛盾，我会根据发言和投票逻辑来投票。
- Day 2 P3: 我是预言家。第一夜验P4是好人，第二夜验P2是好人。昨晚P4被杀，说明狼人就在P5和P6之中。今天我会从这两人中投票，建议好人跟我归票。今晚我验剩下的那个。
- Day 2 P5: P3跳预言家，验了P4和P2是好人，我暂时相信。昨天P1行为可疑被放逐，很可能狼。今晚P4被杀，狼就在剩下的人中。我自己是村民，不是狼，那么狼只能是P6。建议今天归票P6，明天再看P3的查验。
- Day 2 P6: P3跳预言家，我暂时持保留态度。但假设他是真的，他验了P2和P4是好人。P5立刻说狼是我，这太急了吧？如果他是好人，应该更慎重。我建议今天先投P5，让他解释为什么这么肯定，如果他是狼，明天P3可以验我。

## Vote Graph
- Day 1 P1 -> P2
- Day 1 P2 -> P1
- Day 1 P3 -> P1
- Day 1 P4 -> P1
- Day 1 P5 -> P1
- Day 1 P6 -> P1
- Day 2 P2 -> P6
- Day 2 P3 -> P6
- Day 2 P5 -> P6
- Day 2 P6 -> P3

## Metrics
```json
{
  "game_id": "c8390a55-2d9b-4f80-8f2d-ccbd623a23b5",
  "winner": "good",
  "winner_reason": "all_wolves_dead",
  "game_completion_rate": 1.0,
  "illegal_action_rate": 0.0,
  "json_valid_rate": 1.0,
  "repair_success_rate": 1.0,
  "information_leakage_test_pass_rate": 1.0,
  "fallback_rate": 0.0,
  "api_failure_rate": 0.0,
  "speech_consistency_score": 0.82,
  "role_strategy_score": 0.84,
  "vote_reasonability_score": 0.8,
  "skill_usage_score": 1.0,
  "memory_usage_score": 0.78,
  "evidence_usage_score": 0.8,
  "claim_consistency_score": 0.75,
  "seer_check_value": 1.0,
  "witch_poison_accuracy": 1.0,
  "hunter_shot_accuracy": 0.5,
  "werewolf_kill_value": 0.5,
  "villager_vote_accuracy": 0.8,
  "wolf_bluff_success_rate": 0.45,
  "wolf_deception_success": 0.5,
  "good_team_coordination": 0.65,
  "vote_alignment_quality": 0.4,
  "belief_graph_accuracy": 0.40800000000000003,
  "team_strategy_diversity": 0.82,
  "faction_win_rate": 1.0,
  "average_rounds": 2,
  "evolved_vs_baseline_win_rate": 0.0
}
```

## Counterfactual Replay
- Suggested check: rerun from the first exile with an alternative vote target.

## Next Strategy Suggestions
- Wolves should vary public pressure to avoid aligned exposure.
- Good team should consolidate votes earlier around checked information.