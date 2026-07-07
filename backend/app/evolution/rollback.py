from __future__ import annotations


def should_rollback(baseline: dict, candidate: dict) -> bool:
    if candidate.get("illegal_action_rate", 0.0) > baseline.get("illegal_action_rate", 0.0):
        return True
    if candidate.get("fallback_rate", 0.0) > baseline.get("fallback_rate", 0.0) + 0.05:
        return True
    return False

