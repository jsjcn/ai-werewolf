from __future__ import annotations


class ToolRegistry:
    def __init__(self) -> None:
        self.tools: dict[str, str] = {}

    def register(self, name: str, description: str) -> None:
        self.tools[name] = description

    def describe(self) -> dict[str, str]:
        return dict(self.tools)

