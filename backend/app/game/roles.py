from __future__ import annotations

from enum import StrEnum


class Faction(StrEnum):
    GOOD = "good"
    WOLF = "wolf"


class Role(StrEnum):
    WEREWOLF = "werewolf"
    SEER = "seer"
    WITCH = "witch"
    HUNTER = "hunter"
    VILLAGER = "villager"


ROLE_DISPLAY: dict[Role, str] = {
    Role.WEREWOLF: "狼人",
    Role.SEER: "预言家",
    Role.WITCH: "女巫",
    Role.HUNTER: "猎人",
    Role.VILLAGER: "村民",
}

ROLE_FACTION: dict[Role, Faction] = {
    Role.WEREWOLF: Faction.WOLF,
    Role.SEER: Faction.GOOD,
    Role.WITCH: Faction.GOOD,
    Role.HUNTER: Faction.GOOD,
    Role.VILLAGER: Faction.GOOD,
}

STANDARD_9P_ROLES: tuple[Role, ...] = (
    Role.WEREWOLF,
    Role.WEREWOLF,
    Role.WEREWOLF,
    Role.SEER,
    Role.WITCH,
    Role.HUNTER,
    Role.VILLAGER,
    Role.VILLAGER,
    Role.VILLAGER,
)

STANDARD_6P_ROLES: tuple[Role, ...] = (
    Role.WEREWOLF,
    Role.WEREWOLF,
    Role.SEER,
    Role.WITCH,
    Role.VILLAGER,
    Role.VILLAGER,
)


def faction_for_role(role: Role | str) -> Faction:
    return ROLE_FACTION[Role(role)]


def is_god_role(role: Role | str) -> bool:
    return Role(role) in {Role.SEER, Role.WITCH, Role.HUNTER}
