from __future__ import annotations

from app.game.engine import WerewolfEngine
from app.game.roles import Faction, Role
from app.game.win_condition import evaluate_winner


def test_good_win_when_all_wolves_dead() -> None:
    state = WerewolfEngine().setup_game()
    for player in state.players:
        if player.role == Role.WEREWOLF:
            player.alive = False
    winner, reason = evaluate_winner(state)
    assert winner == Faction.GOOD
    assert reason == "all_wolves_dead"


def test_wolves_win_at_parity() -> None:
    state = WerewolfEngine().setup_game()
    good_alive = 0
    for player in state.players:
        if player.role != Role.WEREWOLF:
            good_alive += 1
            player.alive = good_alive <= 2
    winner, reason = evaluate_winner(state)
    assert winner == Faction.WOLF
    assert reason == "wolves_equal_or_outnumber_good"

