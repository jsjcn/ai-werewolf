from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
print(PROJECT_ROOT / "eval_reports" / "demo_report.md")

