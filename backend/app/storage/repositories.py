from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.game.state import GameState

from .models import EventModel, GameModel, PlayerModel


class GameRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def save_game(self, state: GameState) -> None:
        model = self.session.get(GameModel, state.game_id)
        config = state.config.model_dump_json()
        if model is None:
            model = GameModel(
                id=state.game_id,
                status=state.status,
                config=config,
                current_day=state.day,
                current_phase=state.phase.value,
                winner=state.winner.value if state.winner else None,
            )
            self.session.add(model)
        else:
            model.status = state.status
            model.config = config
            model.current_day = state.day
            model.current_phase = state.phase.value
            model.winner = state.winner.value if state.winner else None
        for player in state.players:
            existing = (
                self.session.query(PlayerModel)
                .filter(PlayerModel.game_id == state.game_id, PlayerModel.seat == player.seat)
                .one_or_none()
            )
            if existing is None:
                self.session.add(
                    PlayerModel(
                        game_id=state.game_id,
                        seat=player.seat,
                        name=player.name,
                        role=player.role.value,
                        faction=player.faction.value,
                        alive=player.alive,
                        is_human=player.is_human,
                        strategy_version=player.strategy_version,
                    )
                )
            else:
                existing.alive = player.alive
        for event in state.events:
            if self.session.get(EventModel, event.id) is None:
                self.session.add(
                    EventModel(
                        id=event.id,
                        game_id=state.game_id,
                        day=event.day,
                        phase=event.phase.value,
                        event_type=event.event_type.value,
                        actor_id=event.actor_id,
                        target_id=event.target_id,
                        payload=json.dumps(event.payload, ensure_ascii=False),
                        public_payload=json.dumps(event.public_payload, ensure_ascii=False),
                        private_payload=json.dumps(event.private_payload, ensure_ascii=False),
                    )
                )
        self.session.commit()

