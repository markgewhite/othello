"""Prompt templates."""

from .templates import (
    GAME_SYSTEM_PROMPT,
    FIRST_TURN_PROMPT,
    SUBSEQUENT_TURN_PROMPT,
    NOTEBOOK_UPDATE_PROMPT,
    format_game_system_prompt,
    format_first_turn_prompt,
    format_turn_prompt,
    format_notebook_update_prompt,
)

__all__ = [
    "GAME_SYSTEM_PROMPT",
    "FIRST_TURN_PROMPT",
    "SUBSEQUENT_TURN_PROMPT",
    "NOTEBOOK_UPDATE_PROMPT",
    "format_game_system_prompt",
    "format_first_turn_prompt",
    "format_turn_prompt",
    "format_notebook_update_prompt",
]
