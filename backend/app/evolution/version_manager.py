from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from shutil import copy2

from app.strategy.strategy_diff import diff_files


class VersionManager:
    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        self.strategy_root = project_root / "backend" / "app" / "strategy"
        self.versions_root = self.strategy_root / "versions"

    def ensure_baseline(self) -> Path:
        baseline = self.versions_root / "v0_baseline"
        baseline.mkdir(parents=True, exist_ok=True)
        defaults = self.strategy_root / "default_strategies"
        for path in defaults.glob("*.yaml"):
            dest = baseline / path.name
            if not dest.exists():
                copy2(path, dest)
        meta = baseline / "metadata.json"
        if not meta.exists():
            meta.write_text(
                json.dumps(
                    {
                        "version": "v0_baseline",
                        "parent": None,
                        "promoted": True,
                        "created_at": datetime.now(UTC).isoformat(),
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        return baseline

    def create_version(self, parent: str, configs: dict[str, str], metrics: dict) -> str:
        stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
        version = f"v1_{stamp}" if parent == "v0_baseline" else f"{parent}_next_{stamp}"
        folder = self.versions_root / version
        folder.mkdir(parents=True, exist_ok=True)
        parent_folder = self.versions_root / parent
        for path in parent_folder.glob("*.yaml"):
            copy2(path, folder / path.name)
        for role, text in configs.items():
            (folder / f"{role}.yaml").write_text(text, encoding="utf-8")
        (folder / "metadata.json").write_text(
            json.dumps(
                {
                    "version": version,
                    "parent": parent,
                    "promoted": False,
                    "metrics": metrics,
                    "created_at": datetime.now(UTC).isoformat(),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return version

    def promote(self, version: str) -> None:
        path = self.versions_root / version / "metadata.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["promoted"] = True
        data["promoted_at"] = datetime.now(UTC).isoformat()
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def rollback(self, version: str) -> None:
        path = self.versions_root / version / "metadata.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["rolled_back"] = True
        data["rolled_back_at"] = datetime.now(UTC).isoformat()
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def list_versions(self) -> list[dict]:
        rows = []
        for folder in sorted(self.versions_root.glob("*")):
            meta = folder / "metadata.json"
            if meta.exists():
                rows.append(json.loads(meta.read_text(encoding="utf-8")))
        return rows

    def diff(self, parent: str, version: str) -> str:
        chunks = []
        for role_file in sorted((self.versions_root / version).glob("*.yaml")):
            old = self.versions_root / parent / role_file.name
            chunks.append(diff_files(old, role_file))
        return "\n\n".join(chunks)

