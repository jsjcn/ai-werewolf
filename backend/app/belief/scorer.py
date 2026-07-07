from __future__ import annotations

from .graph import SocialBeliefGraph


def most_suspicious_alive(graph: SocialBeliefGraph, alive_ids: list[int], exclude: set[int] | None = None) -> int | None:
    exclude = exclude or set()
    candidates = [graph.ensure_player(pid) for pid in alive_ids if pid not in exclude]
    if not candidates:
        return None
    return max(candidates, key=lambda node: (node.suspicion_score, node.player_id)).player_id

