"""Client-side rendering (Nokia 3310 monochrome LCD look)."""

from __future__ import annotations

import pygame as pg

from core import config as C
from core.entities import Food, Snake
from core.scene import SceneState
from core.utils import Cell


class Renderer:
    def __init__(
        self,
        screen: pg.Surface,
        config: object = C,
        fonts: dict[str, pg.font.Font] | None = None,
    ) -> None:
        self.screen = screen
        self.config = config
        fonts = fonts or {}
        self.font: pg.font.Font = fonts.get(
            "small", pg.font.SysFont(C.FONT_NAME, C.FONT_SIZE_SMALL, bold=True)
        )
        self.big: pg.font.Font = fonts.get(
            "big", pg.font.SysFont(C.FONT_NAME, C.FONT_SIZE_LARGE, bold=True)
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def clear(self) -> None:
        self.screen.fill(C.LCD_BG)

    def draw_world(self, world: object) -> None:
        if C.DRAW_GRID:
            self._draw_grid()
        for snake in world.snakes.values():
            self._draw_snake(snake)
        if world.food is not None:
            self._draw_food(world.food)

    def draw_hud(self, score: int, hi_score: int) -> None:
        self._draw_text(f"SCORE {score:03d}", 8, 10)
        hi_text = f"HI {hi_score:03d}"
        surf = self.font.render(hi_text, True, C.LCD_FG)
        self.screen.blit(surf, (C.WIDTH - surf.get_width() - 8, 10))
        # Separator line between HUD and play area.
        pg.draw.line(
            self.screen,
            C.LCD_FG,
            (0, C.HUD_HEIGHT - 1),
            (C.WIDTH, C.HUD_HEIGHT - 1),
            1,
        )

    def draw_menu(self) -> None:
        self._draw_text_centered("SNAKE", C.HEIGHT // 2 - 60, big=True)
        self._draw_text_centered("PRESS ENTER", C.HEIGHT // 2 + 20)
        self._draw_text_centered("ARROWS / WASD TO MOVE", C.HEIGHT // 2 + 50)
        self._draw_text_centered("ESC TO QUIT", C.HEIGHT // 2 + 75)

    def draw_game_over(self, final_score: int) -> None:
        self._draw_text_centered("GAME OVER", C.HEIGHT // 2 - 60, big=True)
        self._draw_text_centered(f"SCORE {final_score:03d}", C.HEIGHT // 2 + 20)
        self._draw_text_centered("PRESS ENTER", C.HEIGHT // 2 + 50)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------
    def _draw_grid(self) -> None:
        for col in range(C.COLS + 1):
            x = col * C.CELL_SIZE
            pg.draw.line(
                self.screen,
                C.GRID_LINE,
                (x, C.HUD_HEIGHT),
                (x, C.HUD_HEIGHT + C.ROWS * C.CELL_SIZE),
                1,
            )
        for row in range(C.ROWS + 1):
            y = C.HUD_HEIGHT + row * C.CELL_SIZE
            pg.draw.line(
                self.screen,
                C.GRID_LINE,
                (0, y),
                (C.COLS * C.CELL_SIZE, y),
                1,
            )

    def _draw_snake(self, snake: Snake) -> None:
        for cell in snake.iter_cells():
            pg.draw.rect(self.screen, C.LCD_FG, self._cell_rect(cell, C.SEGMENT_PADDING))

    def _draw_food(self, food: Food) -> None:
        pg.draw.rect(self.screen, C.LCD_FG, self._cell_rect(food.cell, C.FOOD_PADDING))

    def _cell_rect(self, cell: Cell, padding: int) -> pg.Rect:
        cx, cy = cell
        return pg.Rect(
            cx * C.CELL_SIZE + padding,
            C.HUD_HEIGHT + cy * C.CELL_SIZE + padding,
            C.CELL_SIZE - 2 * padding,
            C.CELL_SIZE - 2 * padding,
        )

    def _draw_text(self, text: str, x: int, y: int, big: bool = False) -> None:
        font = self.big if big else self.font
        surf = font.render(text, True, C.LCD_FG)
        self.screen.blit(surf, (x, y))

    def _draw_text_centered(self, text: str, y: int, big: bool = False) -> None:
        font = self.big if big else self.font
        surf = font.render(text, True, C.LCD_FG)
        x = (C.WIDTH - surf.get_width()) // 2
        self.screen.blit(surf, (x, y))
