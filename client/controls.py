"""Local input mapping to `PlayerCommand`."""

from __future__ import annotations

import pygame as pg

from core.commands import PlayerCommand
from core.utils import Cell


_KEY_TO_DIR: dict[int, Cell] = {
    pg.K_UP: (0, -1),
    pg.K_w: (0, -1),
    pg.K_DOWN: (0, 1),
    pg.K_s: (0, 1),
    pg.K_LEFT: (-1, 0),
    pg.K_a: (-1, 0),
    pg.K_RIGHT: (1, 0),
    pg.K_d: (1, 0),
}


class InputMapper:
    """Translates pygame events into `PlayerCommand` values.

    Buffers at most one turn between frames so the player can queue a
    single direction change per tick.
    """

    def __init__(self) -> None:
        self._pending: Cell | None = None

    def handle_event(self, event: pg.event.Event) -> None:
        if event.type != pg.KEYDOWN:
            return
        direction = _KEY_TO_DIR.get(event.key)
        if direction is not None:
            self._pending = direction

    def build_command(self, keys: pg.key.ScancodeWrapper) -> PlayerCommand:
        direction = self._pending
        self._pending = None
        if direction is None:
            return PlayerCommand()
        dx, dy = direction
        return PlayerCommand(
            turn_up=(dy == -1),
            turn_down=(dy == 1),
            turn_left=(dx == -1),
            turn_right=(dx == 1),
        )
