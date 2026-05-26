"""WebSocket server that wraps the Python `core.World`.

Each client connection owns its own `World` instance. The server is
authoritative: it runs the simulation tick on a fixed schedule and
broadcasts state snapshots to the connected client. Commands flow in
the other direction.

Wire protocol (JSON):

Client -> Server:
    {"type": "command", "turn": "up"|"down"|"left"|"right"|null}
    {"type": "command", "action": "start"}    # menu/game-over -> next scene

Server -> Client:
    {"type": "init", "config": {...}}                  # once on connect
    {"type": "state",                                  # every server tick
     "scene": "MENU"|"PLAY"|"GAME_OVER",
     "snake": [[x, y], ...],
     "food": [x, y] | null,
     "score": int, "hi_score": int,
     "events": [str, ...],
     "game_over": bool,
     "tick_hz": float}
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any

# Force headless drivers BEFORE importing pygame.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame as pg  # noqa: E402
import websockets  # noqa: E402
from websockets.server import WebSocketServerProtocol  # noqa: E402

from core import config as C  # noqa: E402
from core.commands import PlayerCommand  # noqa: E402
from core.scene import SceneState  # noqa: E402
from core.world import World  # noqa: E402

log = logging.getLogger("snake.server")

# Server simulation tick (independent from the inner World tick rate).
SERVER_TICK_HZ = 30.0
SERVER_TICK_DT = 1.0 / SERVER_TICK_HZ

_TURN_TO_COMMAND: dict[str, PlayerCommand] = {
    "up": PlayerCommand(turn_up=True),
    "down": PlayerCommand(turn_down=True),
    "left": PlayerCommand(turn_left=True),
    "right": PlayerCommand(turn_right=True),
}


class Session:
    """Per-connection game state."""

    def __init__(self) -> None:
        pg.init()  # safe under SDL dummy drivers.
        self.world = World()
        self.scene: SceneState = SceneState.MENU
        self.hi_score: int = 0
        self.pending_turn: str | None = None
        self.pending_start: bool = False

    # ------------------------------------------------------------------
    # Inbound
    # ------------------------------------------------------------------
    def apply_message(self, message: dict[str, Any]) -> None:
        if message.get("type") != "command":
            return
        if "turn" in message:
            turn = message.get("turn")
            if isinstance(turn, str) and turn in _TURN_TO_COMMAND:
                self.pending_turn = turn
        if message.get("action") == "start":
            self.pending_start = True

    # ------------------------------------------------------------------
    # Tick
    # ------------------------------------------------------------------
    def step(self, dt: float) -> None:
        if self.pending_start:
            self.pending_start = False
            self._advance_scene()

        if self.scene is SceneState.PLAY:
            cmd = (
                _TURN_TO_COMMAND[self.pending_turn]
                if self.pending_turn is not None
                else PlayerCommand()
            )
            self.pending_turn = None
            self.world.update(dt, {C.LOCAL_PLAYER_ID: cmd})
            if self.world.game_over:
                score = self.world.scores.get(C.LOCAL_PLAYER_ID, 0)
                if score > self.hi_score:
                    self.hi_score = score
                self.scene = SceneState.GAME_OVER

    def _advance_scene(self) -> None:
        if self.scene is SceneState.MENU:
            self.world.reset()
            self.scene = SceneState.PLAY
        elif self.scene is SceneState.GAME_OVER:
            self.scene = SceneState.MENU

    # ------------------------------------------------------------------
    # Outbound
    # ------------------------------------------------------------------
    def init_payload(self) -> dict[str, Any]:
        return {
            "type": "init",
            "config": {
                "cols": C.COLS,
                "rows": C.ROWS,
                "cell_size": C.CELL_SIZE,
                "hud_height": C.HUD_HEIGHT,
                "width": C.WIDTH,
                "height": C.HEIGHT,
                "wall_wrap": C.WALL_WRAP,
                "segment_padding": C.SEGMENT_PADDING,
                "food_padding": C.FOOD_PADDING,
                "draw_grid": C.DRAW_GRID,
                "lcd_bg": list(C.LCD_BG),
                "lcd_fg": list(C.LCD_FG),
                "grid_line": list(C.GRID_LINE),
                "tick_start_hz": C.TICK_START_HZ,
                "tick_max_hz": C.TICK_MAX_HZ,
                "events": {
                    "ate_food": C.EVENT_ATE_FOOD,
                    "snake_died": C.EVENT_SNAKE_DIED,
                    "game_over": C.EVENT_GAME_OVER,
                },
            },
        }

    def state_payload(self) -> dict[str, Any]:
        snake = self.world.snakes.get(C.LOCAL_PLAYER_ID)
        food = self.world.food
        return {
            "type": "state",
            "scene": self.scene.name,
            "snake": [list(c) for c in snake.iter_cells()] if snake else [],
            "food": list(food.cell) if food else None,
            "score": self.world.scores.get(C.LOCAL_PLAYER_ID, 0),
            "hi_score": self.hi_score,
            "events": list(self.world.events),
            "game_over": self.world.game_over,
            "tick_hz": self.world.tick_hz,
        }


async def _recv_loop(websocket: WebSocketServerProtocol, session: Session) -> None:
    async for raw in websocket:
        try:
            message = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            continue
        if isinstance(message, dict):
            session.apply_message(message)


async def _tick_loop(websocket: WebSocketServerProtocol, session: Session) -> None:
    loop = asyncio.get_running_loop()
    next_tick = loop.time()
    while True:
        next_tick += SERVER_TICK_DT
        session.step(SERVER_TICK_DT)
        try:
            await websocket.send(json.dumps(session.state_payload()))
        except websockets.ConnectionClosed:
            return
        delay = next_tick - loop.time()
        if delay > 0:
            await asyncio.sleep(delay)
        else:
            # Lagging: drop accumulated time to avoid spiral of death.
            next_tick = loop.time()


async def handler(websocket: WebSocketServerProtocol) -> None:
    peer = getattr(websocket, "remote_address", None)
    log.info("client connected: %s", peer)
    session = Session()
    try:
        await websocket.send(json.dumps(session.init_payload()))
        await asyncio.gather(
            _recv_loop(websocket, session),
            _tick_loop(websocket, session),
        )
    except websockets.ConnectionClosed:
        pass
    finally:
        log.info("client disconnected: %s", peer)


async def serve(host: str = "0.0.0.0", port: int = 8765) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    log.info("Snake WebSocket server listening on ws://%s:%d", host, port)
    async with websockets.serve(handler, host, port):
        await asyncio.Future()  # run forever
