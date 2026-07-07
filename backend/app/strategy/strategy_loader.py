from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

STRATEGY_ROOT = Path(__file__).resolve().parent


class StrategyLoader:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or STRATEGY_ROOT

    def load_role(self, role: str, version: str = "default_strategies") -> dict[str, Any]:
        if version == "default_strategies":
            path = self.root / "default_strategies" / f"{role}.yaml"
        else:
            path = self.root / "versions" / version / f"{role}.yaml"
        if not path.exists():
            return {}
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    def save_role(self, role: str, config: dict[str, Any], version: str) -> Path:
        path = self.root / "versions" / version / f"{role}.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(config, sort_keys=False, allow_unicode=True), encoding="utf-8")
        return path

