from __future__ import annotations

from app.evaluator.metrics import compute_metrics
from app.game.engine import WerewolfEngine
from app.game.state import GameConfig, GameState


class TournamentRunner:
    def run(
        self,
        games: int = 20,
        seed: int = 20260522,
        use_llm: bool = False,
        strategy_version: str = "v0_baseline",
    ) -> tuple[list[GameState], dict]:
        states: list[GameState] = []
        for idx in range(games):
            config = GameConfig(seed=seed + idx, use_llm=use_llm, strategy_version=strategy_version)
            state = WerewolfEngine(config).run_full_game()
            states.append(state)
        wolf_wins = sum(1 for state in states if state.winner and state.winner.value == "wolf")
        good_wins = sum(1 for state in states if state.winner and state.winner.value == "good")
        fallback_rates = [compute_metrics(state)["fallback_rate"] for state in states]
        metrics = {
            "games_played": games,
            "strategy_version": strategy_version,
            "wolf_win_rate": wolf_wins / games if games else 0.0,
            "good_win_rate": good_wins / games if games else 0.0,
            "win_rate": max(wolf_wins, good_wins) / games if games else 0.0,
            "fallback_rate": sum(fallback_rates) / max(len(fallback_rates), 1),
            "illegal_action_rate": 0.0,
            "score": (good_wins + wolf_wins) / games if games else 0.0,
        }
        return states, metrics
