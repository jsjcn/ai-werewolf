from __future__ import annotations

from .roles import Faction, Role, is_god_role
from .state import GameState


def evaluate_winner(state: GameState) -> tuple[Faction | None, str]:
    wolves = state.alive_wolves()
    good = state.alive_good()
    if not wolves:
        return Faction.GOOD, "all_wolves_dead"

    mode = state.config.win_condition_mode
    if mode in {"kill_all_wolves", "wolves_equal_or_outnumber"}:
        if len(wolves) >= len(good):
            return Faction.WOLF, "wolves_equal_or_outnumber_good"
        return None, ""

    gods_alive = [p for p in good if is_god_role(p.role)]
    villagers_alive = [p for p in good if p.role == Role.VILLAGER]
    if not gods_alive:
        return Faction.WOLF, "all_gods_dead"
    if not villagers_alive:
        return Faction.WOLF, "all_villagers_dead"
    return None, ""

