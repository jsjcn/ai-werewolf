from __future__ import annotations

from pydantic import BaseModel, Field


class BeliefNode(BaseModel):
    player_id: int
    claimed_role: str | None = None
    alive: bool = True
    suspicion_score: float = 0.25
    trust_score: float = 0.5
    wolf_likelihood: float = 0.25
    god_likelihood: float = 0.1
    influence_score: float = 0.5
    speech_consistency_score: float = 0.7


class BeliefEdge(BaseModel):
    source: int
    target: int
    relation: str
    weight: float = 1.0
    evidence: str = ""


class SocialBeliefGraph(BaseModel):
    nodes: dict[int, BeliefNode] = Field(default_factory=dict)
    edges: list[BeliefEdge] = Field(default_factory=list)

    def ensure_player(self, player_id: int, alive: bool = True) -> BeliefNode:
        if player_id not in self.nodes:
            self.nodes[player_id] = BeliefNode(player_id=player_id, alive=alive)
        self.nodes[player_id].alive = alive
        return self.nodes[player_id]

    def add_edge(self, source: int, target: int, relation: str, weight: float = 1.0, evidence: str = "") -> None:
        self.edges.append(
            BeliefEdge(source=source, target=target, relation=relation, weight=weight, evidence=evidence)
        )
        target_node = self.ensure_player(target)
        if relation in {"accuse", "vote", "contradict"}:
            target_node.suspicion_score = min(1.0, target_node.suspicion_score + 0.12 * weight)
            target_node.wolf_likelihood = min(1.0, target_node.wolf_likelihood + 0.1 * weight)
            target_node.trust_score = max(0.0, target_node.trust_score - 0.08 * weight)
        if relation in {"defend", "protect", "align"}:
            target_node.trust_score = min(1.0, target_node.trust_score + 0.08 * weight)
            target_node.suspicion_score = max(0.0, target_node.suspicion_score - 0.06 * weight)
        if relation == "claim":
            target_node.claimed_role = evidence
            if evidence in {"seer", "witch", "hunter"}:
                target_node.god_likelihood = min(1.0, target_node.god_likelihood + 0.3)

    def update_from_vote(self, voter_id: int, target_id: int) -> None:
        self.add_edge(voter_id, target_id, "vote", 1.0, "public vote")

    def update_from_speech(self, speaker_id: int, speech: str, player_ids: list[int]) -> None:
        lowered = speech.lower()
        self.ensure_player(speaker_id)
        for pid in player_ids:
            token = f"p{pid}"
            if token in lowered and any(word in lowered for word in ["suspect", "怀疑", "wolf", "狼人面"]):
                self.add_edge(speaker_id, pid, "accuse", 0.8, speech[:120])
            if token in lowered and any(word in lowered for word in ["trust", "protect", "相信", "保"]):
                self.add_edge(speaker_id, pid, "defend", 0.7, speech[:120])
        for role in ["seer", "witch", "hunter", "预言家", "女巫", "猎人"]:
            if role in lowered:
                normalized = {"预言家": "seer", "女巫": "witch", "猎人": "hunter"}.get(role, role)
                self.add_edge(speaker_id, speaker_id, "claim", 1.0, normalized)

    def as_public_dict(self) -> dict:
        return {
            "nodes": [node.model_dump() for node in self.nodes.values()],
            "edges": [edge.model_dump() for edge in self.edges],
        }

