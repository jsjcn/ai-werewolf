from __future__ import annotations

from pathlib import Path

from app.evaluator.self_evaluator import SelfEvaluator


def test_self_evaluation_generates_report_without_subprocesses() -> None:
    root = Path(__file__).resolve().parents[2]
    result = SelfEvaluator(root).run(run_commands=False)
    assert result["overall_status"] in {"PASS", "FAIL"}
    assert (root / "eval_reports" / "self_evaluation_report.md").exists()

