from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.evaluator.self_evaluator import SelfEvaluator  # noqa: E402


def main() -> None:
    result = SelfEvaluator(PROJECT_ROOT).run(run_commands=True)
    print(json.dumps({"overall_status": result["overall_status"]}, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["overall_status"] == "PASS" else 1)


if __name__ == "__main__":
    main()

