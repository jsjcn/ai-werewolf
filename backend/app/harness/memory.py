from __future__ import annotations

from collections import defaultdict


class MemoryStore:
    def __init__(self) -> None:
        self.private: dict[int, list[str]] = defaultdict(list)
        self.public: list[str] = []
        self.wolf_team: list[str] = []

    def add_private(self, player_id: int, text: str) -> None:
        self.private[player_id].append(text)

    def add_public(self, text: str) -> None:
        self.public.append(text)

    def add_wolf_team(self, text: str) -> None:
        self.wolf_team.append(text)

    def summarize_private(self, player_id: int, limit: int = 5) -> str:
        return "\n".join(self.private[player_id][-limit:])

    def summarize_public(self, limit: int = 10) -> str:
        return "\n".join(self.public[-limit:])

    def summarize_wolf_team(self, limit: int = 10) -> str:
        return "\n".join(self.wolf_team[-limit:])

