from __future__ import annotations

from .graph import SocialBeliefGraph


def update_speech(graph: SocialBeliefGraph, speaker_id: int, speech: str, player_ids: list[int]) -> SocialBeliefGraph:
    graph.update_from_speech(speaker_id, speech, player_ids)
    return graph


def update_vote(graph: SocialBeliefGraph, voter_id: int, target_id: int) -> SocialBeliefGraph:
    graph.update_from_vote(voter_id, target_id)
    return graph

