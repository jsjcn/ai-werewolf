from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.game.engine import WerewolfEngine  # noqa: E402
from app.storage.database import SessionLocal, init_db  # noqa: E402
from app.storage.repositories import GameRepository  # noqa: E402


def main() -> None:
    init_db()
    state = WerewolfEngine().run_full_game()
    with SessionLocal() as session:
        GameRepository(session).save_game(state)
    print(f"seeded game {state.game_id}")


if __name__ == "__main__":
    main()

