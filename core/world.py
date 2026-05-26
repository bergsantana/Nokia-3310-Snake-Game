"""Core game rules: the `World` owns simulation state.

Mirrors `asteroids_multiplayer_game/core/world.py`: a single `update(dt, commands)`
entry point, multi-player-ready `dict`-keyed state, and a per-frame
`events: list[str]` consumed by the client layer.
"""

from __future__ import annotations

import pygame as pg

from core import config as C
from core.collisions import CollisionManager, CollisionResult
from core.commands import PlayerCommand
from core.entities import Food, PlayerId, Snake
from core.utils import Cell, random_empty_cell


# Translation table: command flag -> direction vector.
_COMMAND_TO_DIR: list[tuple[str, Cell]] = [
    ("turn_up", (0, -1)),
    ("turn_down", (0, 1)),
    ("turn_left", (-1, 0)),
    ("turn_right", (1, 0)),
]


class World:
    """Game state and per-tick simulation."""

    def __init__(self) -> None:
        self.snakes: dict[PlayerId, Snake] = {}
        self.food: Food | None = None
        self.all_sprites: pg.sprite.Group = pg.sprite.Group()
        self.scores: dict[PlayerId, int] = {}
        self.alive: dict[PlayerId, bool] = {}

        self.tick_hz: float = C.TICK_START_HZ
        self._tick_accumulator: float = 0.0

        self.events: list[str] = []
        self.game_over: bool = False

        self.collisions = CollisionManager()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def begin_frame(self) -> None:
        self.events.clear()

    def reset(self, player_ids: list[PlayerId] | None = None) -> None:
        """Reset the world. If `player_ids` is None, spawns only the local player."""
        self.snakes.clear()
        self.scores.clear()
        self.alive.clear()
        self.all_sprites.empty()
        self.food = None
        self.tick_hz = C.TICK_START_HZ
        self._tick_accumulator = 0.0
        self.events.clear()
        self.game_over = False

        if player_ids is None:
            player_ids = [C.LOCAL_PLAYER_ID]
        for pid in player_ids:
            self.spawn_player(pid)
        self.spawn_food()

    def spawn_player(self, player_id: PlayerId) -> None:
        head, direction = C.START_POSITIONS.get(
            player_id, (C.START_HEAD_CELL, C.START_DIRECTION)
        )
        snake = Snake(
            player_id=player_id,
            start_head=head,
            start_dir=direction,
            start_length=C.START_LENGTH,
        )
        self.snakes[player_id] = snake
        self.scores[player_id] = 0
        self.alive[player_id] = True
        self.all_sprites.add(snake)

    def remove_player(self, player_id: PlayerId) -> None:
        """Remove a player entirely (used when a client disconnects)."""
        snake = self.snakes.pop(player_id, None)
        if snake is not None:
            self.all_sprites.remove(snake)
        self.scores.pop(player_id, None)
        self.alive.pop(player_id, None)

    def spawn_food(self) -> None:
        occupied: set[Cell] = set()
        for snake in self.snakes.values():
            occupied.update(snake.body)
        cell = random_empty_cell(occupied, C.COLS, C.ROWS)
        if cell is None:
            self.food = None
            return
        if self.food is not None:
            self.all_sprites.remove(self.food)
        self.food = Food(cell)
        self.all_sprites.add(self.food)

    # ------------------------------------------------------------------
    # Per-frame update
    # ------------------------------------------------------------------
    def update(
        self,
        dt: float,
        commands_by_player_id: dict[PlayerId, PlayerCommand],
    ) -> None:
        self.begin_frame()
        if self.game_over:
            return

        self._apply_commands(commands_by_player_id)

        tick_period = 1.0 / self.tick_hz
        self._tick_accumulator += dt
        # Safety cap: avoid spiral-of-death if dt is huge.
        max_steps_per_frame = 4
        steps = 0
        while self._tick_accumulator >= tick_period and steps < max_steps_per_frame:
            self._tick_accumulator -= tick_period
            self._step()
            steps += 1
            if self.game_over:
                break

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------
    def _apply_commands(
        self, commands_by_player_id: dict[PlayerId, PlayerCommand]
    ) -> None:
        for pid, cmd in commands_by_player_id.items():
            snake = self.snakes.get(pid)
            if snake is None or not snake.alive:
                continue
            for flag, direction in _COMMAND_TO_DIR:
                if getattr(cmd, flag):
                    snake.request_turn(direction)
                    break

    def _step(self) -> None:
        for snake in self.snakes.values():
            if snake.alive:
                snake.advance(C.WALL_WRAP, C.COLS, C.ROWS)

        result = self.collisions.resolve(
            self.snakes, self.food, C.COLS, C.ROWS, C.WALL_WRAP
        )
        self._apply_result(result)

    def _apply_result(self, result: CollisionResult) -> None:
        self.events.extend(result.events)

        for pid, delta in result.score_deltas.items():
            self.scores[pid] = self.scores.get(pid, 0) + delta

        for pid in result.snake_deaths:
            self._kill_snake(pid)

        if result.foods_to_respawn:
            self.spawn_food()

        self._maybe_speed_up()

        if self.snakes:
            alive_count = sum(1 for s in self.snakes.values() if s.alive)
            # Deathmatch: with 2+ players the round ends when one is left.
            # Solo: the round ends only when the lone snake dies.
            threshold = 1 if len(self.snakes) >= 2 else 0
            if alive_count <= threshold and not self.game_over:
                self.game_over = True
                self.events.append(C.EVENT_GAME_OVER)

    def _kill_snake(self, pid: PlayerId) -> None:
        snake = self.snakes.get(pid)
        if snake is None:
            return
        snake.alive = False
        self.alive[pid] = False

    def _maybe_speed_up(self) -> None:
        if not self.scores:
            return
        best = max(self.scores.values())
        target = min(
            C.TICK_MAX_HZ,
            C.TICK_START_HZ + (best // C.SPEED_UP_EVERY_POINTS) * C.TICK_STEP_HZ,
        )
        if target > self.tick_hz:
            self.tick_hz = target
