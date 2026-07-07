from __future__ import annotations

from fastapi import APIRouter

from app.game.roles import ROLE_DISPLAY, Role

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("")
def list_agents() -> dict:
    return {
        "roles": [
            {"role": role.value, "display": ROLE_DISPLAY[role], "prompt": f"prompts/{role.value}.md"}
            for role in Role
        ]
    }

