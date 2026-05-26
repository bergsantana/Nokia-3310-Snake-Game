"""Game entities for Snake."""

from __future__ import annotations

from collections import deque
from typing import Iterable

import pygame as pg

from core import config as C
from core.utils import Cell, opposite, wrap_cell

PlayerId = int


class Snake(pg.sprite.Sprite):
    """A grid-bound snake controlled by a single player."""

    def __init__(
        self,
        player_id: PlayerId,
        start_head: Cell,
        start_dir: Cell,
        start_length: int,
    ) -> None:
        super().__init__()
        self.player_id: PlayerId = player_id
        self.direction: Cell = start_dir
        self.pending_direction: Cell = start_dir
        self.pending_growth: int = 0
        self.alive: bool = True

        # Body: head at index 0, growing tail-ward.
        dx, dy = start_dir
        hx, hy = start_head
        self.body: deque[Cell] = deque(
            (hx - dx * i, hy - dy * i) for i in range(start_length)
        )

        self.rect = pg.Rect(0, 0, C.CELL_SIZE, C.CELL_SIZE)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def head(self) -> Cell:
        return self.body[0]

    def iter_cells(self) -> Iterable[Cell]:
        return iter(self.body)

    def occupies(self, cell: Cell) -> bool:
        return cell in self.body

    def request_turn(self, new_dir: Cell) -> None:
        """Buffer a direction change for the next tick. Rejects 180° flips."""
        if new_dir == opposite(self.direction):
            return
        self.pending_direction = new_dir

    def grow(self, n: int = 1) -> None:
        self.pending_growth += n

    def advance(self, wrap: bool, cols: int, rows: int) -> Cell:
        """Advance one tick. Returns the new head cell."""
        self.direction = self.pending_direction
        dx, dy = self.direction
        hx, hy = self.body[0]
        new_head: Cell = (hx + dx, hy + dy)
        if wrap:
            new_head = wrap_cell(new_head, cols, rows)

        self.body.appendleft(new_head)
        if self.pending_growth > 0:
            self.pending_growth -= 1
        else:
            self.body.pop()
        return new_head


class Food(pg.sprite.Sprite):
    """A single piece of food on the grid."""

    def __init__(self, cell: Cell) -> None:
        super().__init__()
        self.cell: Cell = cell
        self.rect = pg.Rect(0, 0, C.CELL_SIZE, C.CELL_SIZE)
