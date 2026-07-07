from __future__ import annotations

import difflib
from pathlib import Path


def diff_text(old: str, new: str, old_name: str = "old", new_name: str = "new") -> str:
    return "\n".join(
        difflib.unified_diff(
            old.splitlines(),
            new.splitlines(),
            fromfile=old_name,
            tofile=new_name,
            lineterm="",
        )
    )


def diff_files(old_path: Path, new_path: Path) -> str:
    old = old_path.read_text(encoding="utf-8") if old_path.exists() else ""
    new = new_path.read_text(encoding="utf-8") if new_path.exists() else ""
    return diff_text(old, new, str(old_path), str(new_path))

