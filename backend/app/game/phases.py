from __future__ import annotations

from enum import StrEnum


class Phase(StrEnum):
    SETUP = "setup"
    NIGHT_START = "night_start"
    WEREWOLF_KILL = "werewolf_kill"
    SEER_CHECK = "seer_check"
    WITCH_ACTION = "witch_action"
    NIGHT_RESOLUTION = "night_resolution"
    LAST_WORDS = "last_words"
    DAY_ANNOUNCEMENT = "day_announcement"
    SPEECH = "speech"
    VOTE = "vote"
    EXILE_RESOLUTION = "exile_resolution"
    HUNTER_SHOT = "hunter_shot"
    WIN_CHECK = "win_check"
    GAME_END = "game_end"

