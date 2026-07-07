from __future__ import annotations

from pathlib import Path

import yaml

from app.evaluator.badcase_miner import mine_bad_cases
from app.game.state import GameState


class EvolverAgent:
    allowed_numeric_keys = {
        "bluffing",
        "aggression",
        "teammate_protection",
        "seer_hunting",
        "vote_following",
        "claim_frequency",
        "accuse_strength",
        "defense_strength",
        "trust_threshold",
        "suspicion_threshold",
    }

    def __init__(self, strategy_root: Path) -> None:
        self.strategy_root = strategy_root

    def evolve(self, states: list[GameState], parent_version: str = "v0_baseline") -> dict[str, str]:
        del parent_version
        bad_cases = [case for state in states for case in mine_bad_cases(state)]
        wolf_lost = sum(1 for state in states if state.winner and state.winner.value == "good")
        configs: dict[str, str] = {}
        baseline = self.strategy_root / "versions" / "v0_baseline"
        for path in baseline.glob("*.yaml"):
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            role = data.get("role", path.stem)
            self._nudge(data, role, wolf_lost=wolf_lost, bad_case_count=len(bad_cases))
            data["version"] = "evolved_candidate"
            configs[role] = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
        return configs

    def _nudge(self, data: dict, role: str, wolf_lost: int, bad_case_count: int) -> None:
        for section in data.values():
            if isinstance(section, dict):
                for key, value in list(section.items()):
                    if key in self.allowed_numeric_keys and isinstance(value, (float, int)):
                        delta = 0.03
                        if role == "werewolf" and wolf_lost:
                            delta = 0.05
                        if bad_case_count:
                            delta += 0.01
                        section[key] = max(0.0, min(1.0, round(float(value) + delta, 3)))

