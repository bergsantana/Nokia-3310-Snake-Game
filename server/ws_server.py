"""WebSocket server that hosts a shared multiplayer `core.World`.

All connected clients share one authoritative `World` instance and one
scene state machine. The server assigns a player id (1..MAX_PLAYERS) on
connect, spawns/removes snakes at the world level, aggregates inbound
commands per tick and broadcasts a single state snapshot to everyone.

Wire protocol (JSON):

Client -> Server:
    {"type": "command", "turn": "up"|"down"|"left"|"right"}
    {"type": "command", "action": "start"}    # MENU -> PLAY, GAME_OVER -> MENU

Server -> Client:
    {"type": "init",
     "your_player_id": int,
     "max_players": int,
     "config": {...}}                                      # once on connect

    {"type": "state",                                      # every server tick
     "scene": "MENU"|"PLAY"|"GAME_OVER",
     "snakes": {pid: [[x,y], ...], ...},
     "alive":  {pid: bool, ...},
     "scores": {pid: int, ...},
     "food":   [x, y] | null,
     "hi_score": int,
     "events": [str, ...],
     "game_over": bool,
     "connected_players": [pid, ...],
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


class GameRoom:
    """A single shared world plus its connected clients."""

    def __init__(self) -> None:
        pg.init()  # safe under SDL dummy drivers.
        self.world = World()
        self.scene: SceneState = SceneState.MENU
        self.hi_score: int = 0

        # pid -> websocket
        self.connections: dict[int, WebSocketServerProtocol] = {}
        # pid -> last requested turn ("up"/"down"/...), consumed on next tick
        self.pending_turns: dict[int, str] = {}
        # any client may request a scene advance; latched until next tick
        self.start_requested: bool = False

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------
    def assign_player_id(self) -> int | None:
        for pid in range(1, C.MAX_PLAYERS + 1):
            if pid not in self.connections:
                return pid
        return None

    def add_connection(
        self, websocket: WebSocketServerProtocol
    ) -> int | None:
        pid = self.assign_player_id()
        if pid is None:
            return None
        self.connections[pid] = websocket
        return pid

    def remove_connection(self, pid: int) -> None:
        self.connections.pop(pid, None)
        self.pending_turns.pop(pid, None)
        # If a round is in progress, remove the snake too.
        if self.scene is SceneState.PLAY:
            self.world.remove_player(pid)

    # ------------------------------------------------------------------
    # Inbound
    # ------------------------------------------------------------------
    def apply_message(self, pid: int, message: dict[str, Any]) -> None:
        if message.get("type") != "command":
            return
        turn = message.get("turn")
        if isinstance(turn, str) and turn in _TURN_TO_COMMAND:
            self.pending_turns[pid] = turn
        if message.get("action") == "start":
            self.start_requested = True

    # ------------------------------------------------------------------
    # Tick
    # ------------------------------------------------------------------
    def step(self, dt: float) -> None:
        if self.start_requested:
            self.start_requested = False
            self._advance_scene()

        if self.scene is SceneState.PLAY:
            commands: dict[int, PlayerCommand] = {}
            for pid in self.world.snakes:
                turn = self.pending_turns.pop(pid, None)
                if turn is not None:
                    commands[pid] = _TURN_TO_COMMAND[turn]
            # Drop any pending turns for non-spawned pids.
            self.pending_turns.clear()

            self.world.update(dt, commands)

            if self.world.game_over:
                best = max(self.world.scores.values(), default=0)
                if best > self.hi_score:
                    self.hi_score = best
                self.scene = SceneState.GAME_OVER
        else:
            # No simulation outside PLAY; discard any stray turn buffer.
            self.pending_turns.clear()

    def _advance_scene(self) -> None:
        if self.scene is SceneState.MENU:
            player_ids = sorted(self.connections.keys())
            if not player_ids:
                return
            self.world.reset(player_ids)
            self.scene = SceneState.PLAY
        elif self.scene is SceneState.GAME_OVER:
            self.scene = SceneState.MENU

    # ------------------------------------------------------------------
    # Outbound
    # ------------------------------------------------------------------
    def init_payload(self, your_player_id: int) -> dict[str, Any]:
        return {
            "type": "init",
            "your_player_id": your_player_id,
            "max_players": C.MAX_PLAYERS,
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
                "player_colors": {
                    str(pid): list(rgb) for pid, rgb in C.PLAYER_COLORS.items()
                },
                "events": {
                    "ate_food": C.EVENT_ATE_FOOD,
                    "snake_died": C.EVENT_SNAKE_DIED,
                    "game_over": C.EVENT_GAME_OVER,
                },
            },
        }

    def state_payload(self) -> dict[str, Any]:
        snakes_out: dict[str, list[list[int]]] = {}
        alive_out: dict[str, bool] = {}
        for pid, snake in self.world.snakes.items():
            snakes_out[str(pid)] = [list(c) for c in snake.iter_cells()]
            alive_out[str(pid)] = bool(snake.alive)
        scores_out = {str(pid): s for pid, s in self.world.scores.items()}
        food = self.world.food
        return {
            "type": "state",
            "scene": self.scene.name,
            "snakes": snakes_out,
            "alive": alive_out,
            "scores": scores_out,
            "food": list(food.cell) if food else None,
            "hi_score": self.hi_score,
            "events": list(self.world.events),
            "game_over": self.world.game_over,
            "connected_players": sorted(self.connections.keys()),
            "tick_hz": self.world.tick_hz,
        }


async def _broadcast(room: GameRoom, payload: dict[str, Any]) -> None:
    if not room.connections:
        return
    data = json.dumps(payload)
    stale: list[int] = []
    for pid, ws in room.connections.items():
        try:
            await ws.send(data)
        except websockets.ConnectionClosed:
            stale.append(pid)
    for pid in stale:
        room.remove_connection(pid)


async def _recv_loop(
    room: GameRoom, pid: int, websocket: WebSocketServerProtocol
) -> None:
    async for raw in websocket:
        try:
            message = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            continue
        if isinstance(message, dict):
            room.apply_message(pid, message)


async def _tick_loop(room: GameRoom) -> None:
    loop = asyncio.get_running_loop()
    next_tick = loop.time()
    while True:
        next_tick += SERVER_TICK_DT
        room.step(SERVER_TICK_DT)
        await _broadcast(room, room.state_payload())
        delay = next_tick - loop.time()
        if delay > 0:
            await asyncio.sleep(delay)
        else:
            # Lagging: drop accumulated time to avoid spiral of death.
            next_tick = loop.time()


def make_handler(room: GameRoom):
    async def handler(websocket: WebSocketServerProtocol) -> None:
        peer = getattr(websocket, "remote_address", None)
        pid = room.add_connection(websocket)
        if pid is None:
            log.info("rejecting %s: room full", peer)
            try:
                await websocket.send(
                    json.dumps({"type": "error", "reason": "room_full"})
                )
                await websocket.close(code=1013, reason="room full")
            except websockets.ConnectionClosed:
                pass
            return
        log.info("client connected: %s as player %d", peer, pid)
        try:
            await websocket.send(json.dumps(room.init_payload(pid)))
            await _recv_loop(room, pid, websocket)
        except websockets.ConnectionClosed:
            pass
        finally:
            room.remove_connection(pid)
            log.info("client disconnected: %s (player %d)", peer, pid)

    return handler


async def serve(host: str = "0.0.0.0", port: int = 8765) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    log.info("Snake WebSocket server listening on ws://%s:%d", host, port)
    room = GameRoom()
    tick_task = asyncio.create_task(_tick_loop(room))
    try:
        async with websockets.serve(make_handler(room), host, port):
            await asyncio.Future()  # run forever
    finally:
        tick_task.cancel()
