"""Collision rules for Snake.

Mirrors the `CollisionManager` / `CollisionResult` pattern from
`asteroids_multiplayer_game/core/collisions.py`.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core import config as C
from core.entities import Food, PlayerId, Snake
from core.utils import Cell


@dataclass
class CollisionResult:
    events: list[str] = field(default_factory=list)
    score_deltas: dict[PlayerId, int] = field(default_factory=dict)
    snake_deaths: list[PlayerId] = field(default_factory=list)
    foods_to_respawn: list[Cell] = field(default_factory=list)


class CollisionManager:
    """Resolves wall, self, other-snake and food collisions."""

    def resolve(
        self,
        snakes: dict[PlayerId, Snake],
        food: Food | None,
        cols: int,
        rows: int,
        wall_wrap: bool,
    ) -> CollisionResult:
        result = CollisionResult()

        for pid, snake in snakes.items():
            if not snake.alive:
                continue

            head = snake.head()

            if self._wall(head, cols, rows, wall_wrap):
                print(f"Player {pid} hit the wall at {head}.")
                self._kill(result, pid)
                continue

            if self._self(snake):
                print(f"Player {pid} collided with itself at {head}.")
                self._kill(result, pid)
                continue

            others = [s for opid, s in snakes.items() if opid != pid and s.alive]
            if self._other_snakes(head, others):
                print(f"Player {pid} collided with another snake at {head}.")
                self._kill(result, pid)
                continue

            if food is not None and self._food(head, food):
                print(f"Player {pid} ate food at {head}.")
                result.events.append(C.EVENT_ATE_FOOD)
                result.score_deltas[pid] = result.score_deltas.get(pid, 0) + 1
                result.foods_to_respawn.append(food.cell)
                snake.grow(1)

        return result

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _wall(head: Cell, cols: int, rows: int, wall_wrap: bool) -> bool:
        if wall_wrap:
            return False
        hx, hy = head
        return hx < 0 or hx >= cols or hy < 0 or hy >= rows

    @staticmethod
    def _self(snake: Snake) -> bool:
        head = snake.head()
        # Body[0] is the head itself; check the rest.
        for i, cell in enumerate(snake.body):
            if i == 0:
                continue
            if cell == head:
                return True
        return False

    @staticmethod
    def _other_snakes(head: Cell, others: list[Snake]) -> bool:
        for other in others:
            if head in other.body:
                return True
        return False

    @staticmethod
    def _food(head: Cell, food: Food) -> bool:
        return head == food.cell

    @staticmethod
    def _kill(result: CollisionResult, pid: PlayerId) -> None:
        if pid not in result.snake_deaths:
            result.snake_deaths.append(pid)
            result.events.append(C.EVENT_SNAKE_DIED)
