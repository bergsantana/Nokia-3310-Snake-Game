"""Math and grid utility helpers (framework-light)."""

from __future__ import annotations

import random
from typing import Iterable

import pygame as pg

from core import config as C

Vec = pg.math.Vector2
Cell = tuple[int, int]


def cell_to_pixel(cell: Cell) -> Vec:
    """Top-left pixel of `cell`, offset by the HUD band."""
    cx, cy = cell
    return Vec(cx * C.CELL_SIZE, C.HUD_HEIGHT + cy * C.CELL_SIZE)


def wrap_cell(cell: Cell, cols: int, rows: int) -> Cell:
    """Toroidal wrap around a `cols x rows` grid."""
    cx, cy = cell
    return (cx % cols, cy % rows)


def opposite(direction: Cell) -> Cell:
    """Return the 180-degree opposite of a unit direction."""
    dx, dy = direction
    return (-dx, -dy)


def random_empty_cell(
    occupied: Iterable[Cell], cols: int, rows: int
) -> Cell | None:
    """Pick a random cell not in `occupied`. Returns None if the grid is full."""
    occupied_set = set(occupied)
    total = cols * rows
    if len(occupied_set) >= total:
        return None
    while True:
        cell = (random.randrange(cols), random.randrange(rows))
        if cell not in occupied_set:
            return cell
