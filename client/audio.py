"""Sound effect loading. Missing files are tolerated."""

from __future__ import annotations

import os
from dataclasses import dataclass

import pygame as pg

from core import config as C


@dataclass(slots=True)
class SoundPack:
    eat: pg.mixer.Sound | None
    game_over: pg.mixer.Sound | None


def _try_load(base_path: str, filename: str) -> pg.mixer.Sound | None:
    path = os.path.join(base_path, filename)
    if not os.path.isfile(path):
        return None
    try:
        return pg.mixer.Sound(path)
    except pg.error:
        return None


def load_sounds(base_path: str) -> SoundPack:
    return SoundPack(
        eat=_try_load(base_path, C.EAT_SOUND),
        game_over=_try_load(base_path, C.DEATH_SOUND),
    )
