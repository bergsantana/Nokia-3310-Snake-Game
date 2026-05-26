# Snake (Nokia 3310 clone)

A faithful recreation of the classic **Snake** game from the Nokia 3310, built in Python with [pygame](https://www.pygame.org/). The project mirrors the architecture of the sibling [asteroids_multiplayer_game](../asteroids_multiplayer_game/) so the two codebases share the same conventions (core/client split, frozen `PlayerCommand`, `SceneState` enum, `CollisionManager`, event-driven audio, dict-keyed players ready for multiplayer).

The project ships **two interchangeable clients** that talk to the same `core/` rules:

1. **Local pygame client** (`client/`) — standalone, in-process. Run `python main.py`.
2. **Next.js / React client** (`react-client/`) — browser UI that connects over WebSocket to a Python server (`server/`) which owns the authoritative `World`.

![style](https://img.shields.io/badge/style-Nokia%203310%20LCD-9bbc0f) ![python](https://img.shields.io/badge/python-3.10%2B-blue) ![pygame](https://img.shields.io/badge/pygame-%E2%89%A52.1-green) ![next](https://img.shields.io/badge/next.js-15-black) ![ws](https://img.shields.io/badge/transport-websockets-blue)

---

## Features

- Authentic Nokia LCD palette (pale yellow-green background, dark olive pixels).
- Grid-based movement with a deterministic **tick accumulator** (simulation 8 → 16 Hz, render at 60 FPS).
- Speed increases every few points eaten.
- Walls kill (configurable via `WALL_WRAP` flag).
- 180° instant reversals rejected.
- Single buffered turn per tick (matches the original handling).
- Scene state machine: `MENU` → `PLAY` → `GAME_OVER`.
- Optional sound effects (game runs silently if assets are missing).
- In-memory hi-score.
- Multiplayer-ready core (dict-keyed snakes, scores, alive flags; `World.update` accepts a `dict[player_id, PlayerCommand]`).

---

## Installation

### Prerequisites

- **Python 3.10+** (uses `dict[..., ...]` and `int | None` syntax).
- **pygame ≥ 2.1**.
- A working SDL audio device is *not* required — missing audio gracefully degrades to silence.

### Setup

```bash
# from the repository root
cd snake-game

# create a virtualenv (recommended)
python3 -m venv venv
source venv/bin/activate         # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

Or reuse the sibling project's venv:

```bash
../asteroids_multiplayer_game/venv/bin/python -m pip install -r requirements.txt
```

### (Optional) sound effects

Drop two WAV files into [assets/sounds/](assets/sounds/):

| File            | Played when             |
| --------------- | ----------------------- |
| `eat.wav`       | Snake eats food         |
| `game_over.wav` | Snake dies (game ends)  |

The game runs fine without them.

---

## Running

### Mode A — Local pygame client (single process)

```bash
cd snake-game
python main.py
```

If you encounter `Couldn't open audio device`, run with a dummy audio driver:

```bash
SDL_AUDIODRIVER=dummy python main.py
```

For headless smoke testing (CI, SSH session, etc.):

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python main.py
```

### Mode B — Python server + Next.js client (browser)

This mode runs the **same** `core/World` headlessly inside a Python WebSocket server, and renders the game in the browser with a thin Next.js client. The server is **authoritative**: ticks, collisions, scoring, and game-over all run server-side; the client only sends `PlayerCommand`s and renders state frames.

**Terminal 1 — start the Python server** (default `ws://0.0.0.0:8765`, sim driven at 30 Hz):

```bash
cd snake-game
pip install -r requirements.txt          # installs pygame + websockets
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python -m server
# optional flags: --host 127.0.0.1 --port 8765
```

The `SDL_*=dummy` env vars let pygame initialize without a real display/audio device on a server box. They are not required on a desktop machine.

**Terminal 2 — start the Next.js client** (Node 18+ recommended):

```bash
cd snake-game/react-client
npm install
npm run dev
# open http://localhost:3000
```

To point the browser client at a non-default server URL, copy `.env.local.example` to `.env.local` and edit `NEXT_PUBLIC_SNAKE_WS_URL`.

**Wire protocol** (JSON over WebSocket):

| Direction         | Shape                                                                                        |
| ----------------- | -------------------------------------------------------------------------------------------- |
| server → client   | `{type:"init", config:{cols,rows,cell_size,hud_height,width,height,lcd_bg,lcd_fg,...}}`      |
| server → client   | `{type:"state", scene, snake:[[x,y],...], food:[x,y]\|null, score, hi_score, events, game_over, tick_hz}` |
| client → server   | `{type:"command", turn:"up"\|"down"\|"left"\|"right"}`                                       |
| client → server   | `{type:"command", action:"start"}` (advances `MENU`→`PLAY` and `GAME_OVER`→`MENU`)            |

The server pushes `state` frames at `SERVER_TICK_HZ = 30` (configurable in `server/ws_server.py`); the underlying simulation still ticks at `tick_hz` (8 → 16) inside `core/World`.

---

## Controls

| Key                  | Action                            |
| -------------------- | --------------------------------- |
| `↑` / `W`            | Turn up                           |
| `↓` / `S`            | Turn down                         |
| `←` / `A`            | Turn left                         |
| `→` / `D`            | Turn right                        |
| `Enter`              | Start game / return to menu       |
| `Esc`                | Quit                              |

A direction request that would reverse the snake 180° is silently ignored.

---

## Project Structure

```text
snake-game/
├── assets/sounds/        # optional WAV files (eat, game_over)
├── client/               # pygame I/O layer (local client)
│   ├── audio.py          # SoundPack + load_sounds()
│   ├── audio_manager.py  # plays sounds from world.events
│   ├── controls.py       # InputMapper -> PlayerCommand
│   ├── game.py           # main loop, scene state machine
│   └── renderer.py       # LCD-style drawing
├── core/                 # game rules, no pygame I/O
│   ├── collisions.py     # CollisionManager + CollisionResult
│   ├── commands.py       # PlayerCommand (frozen dataclass)
│   ├── config.py         # ALL constants live here
│   ├── entities.py       # Snake, Food
│   ├── scene.py          # SceneState enum
│   ├── utils.py          # Vec alias + grid helpers
│   └── world.py          # World: state + update(dt, commands)
├── server/               # WebSocket server, hosts core/ headlessly
│   ├── __main__.py       # `python -m server --host ... --port ...`
│   └── ws_server.py      # JSON wire protocol, 30 Hz authoritative loop
├── react-client/         # Next.js 15 + React 19 + TypeScript browser client
│   ├── app/              # App Router pages (layout, page, globals.css)
│   ├── components/       # SnakeCanvas (HTML canvas LCD renderer)
│   └── lib/              # protocol types, useSnakeServer, useKeyboard
├── docs/ARCHITECTURE.md  # detailed architecture document
├── main.py               # 2-line entry point for the pygame client
└── requirements.txt
```

---

## Architecture

Two layers, strict dependency direction: **`client/ → core/`** (never the reverse).

- **`core/`** owns the rules, state, and entities. Pygame usage is limited to `pg.math.Vector2`, `pg.sprite.Sprite`, `pg.sprite.Group`, and `pg.Rect` — no `pg.draw`, `pg.mixer`, `pg.event`, `pg.key`, or `pg.display`.
- **`client/`** owns pygame I/O: input mapping, rendering, audio playback, and the pygame lifecycle.

Communication out of `core/` happens through a per-frame `events: list[str]` populated by `World` and consumed by `AudioManager` (and, in principle, any other listener).

### C4 — Level 1: Context

```mermaid
graph LR
    Player(("Player"))
    Game["snake-game<br/>(pygame app)"]
    OS[/"Host OS<br/>SDL: video, audio, input"/]

    Player -- "keyboard input" --> Game
    Game -- "pixels, audio" --> Player
    Game -- "video / audio / input syscalls" --> OS
```

#### C4 — Level 1: Context (networked mode)

```mermaid
graph LR
    Player(("Player"))
    Browser["Browser<br/>(Next.js client)"]
    Server["Python server<br/>(headless core/World)"]

    Player -- "keyboard" --> Browser
    Browser -- "pixels (canvas)" --> Player
    Browser <-. "WebSocket<br/>JSON commands + state" .-> Server
```

### C4 — Level 2: Containers (networked mode)

```mermaid
graph TD
    subgraph Browser["Browser"]
        UI["react-client/<br/>app, components, lib"]
        WSC["WebSocket client<br/>useSnakeServer"]
        CV["SnakeCanvas<br/>(HTML canvas)"]
        KB["useKeyboard<br/>(arrows / WASD / Enter)"]
    end

    subgraph PyServer["Python server process"]
        WS["server/ws_server.py<br/>asyncio + websockets"]
        SES["Session<br/>world + scene + hi_score"]
        W2["core/World"]
    end

    UI --> CV
    UI --> KB
    UI --> WSC
    KB -- "PlayerCommand" --> WSC
    WSC <-. "JSON over WS" .-> WS
    WS --> SES
    SES --> W2
```

### C4 — Level 2: Containers (local pygame mode)

```mermaid
graph TD
    subgraph client["client/  (pygame I/O)"]
        G["game.py<br/>main loop + scenes"]
        IM["controls.py<br/>InputMapper"]
        R["renderer.py<br/>Renderer"]
        AM["audio_manager.py<br/>AudioManager"]
        A["audio.py<br/>SoundPack / load_sounds"]
    end

    subgraph core["core/  (rules, no pygame I/O)"]
        W["world.py<br/>World"]
        E["entities.py<br/>Snake, Food"]
        CO["collisions.py<br/>CollisionManager"]
        CM["commands.py<br/>PlayerCommand"]
        SC["scene.py<br/>SceneState"]
        U["utils.py<br/>Vec, grid helpers"]
        CF["config.py<br/>constants + event names"]
    end

    M["main.py"] --> G

    G --> IM
    G --> R
    G --> AM
    G --> W
    G --> SC
    G --> CF

    IM --> CM
    IM --> U
    AM --> A
    AM --> CF
    R --> E
    R --> SC
    R --> CF
    R --> U

    W --> CO
    W --> E
    W --> CM
    W --> U
    W --> CF
    CO --> E
    CO --> U
    CO --> CF
    E --> U
    E --> CF
    U --> CF
```

### C4 — Level 3: Components inside `World`

```mermaid
graph LR
    subgraph world["World"]
        ST["state:<br/>snakes, food, scores,<br/>alive, tick_hz, events"]
        APP["_apply_commands"]
        ACC["tick accumulator<br/>(dt -> N ticks)"]
        STEP["_step:<br/>advance snakes"]
        RES["_apply_result"]
        SU["_maybe_speed_up"]
    end

    CMD["PlayerCommand"] --> APP
    APP --> ST
    DT["dt (frame)"] --> ACC
    ACC --> STEP
    STEP --> ST
    STEP --> CMR["CollisionManager.resolve"]
    CMR --> CR["CollisionResult<br/>(events, score_deltas,<br/>snake_deaths, foods_to_respawn)"]
    CR --> RES
    RES --> ST
    RES --> SU
    SU --> ST
    RES --> EVT["world.events"]
```

### Per-frame data flow

```mermaid
sequenceDiagram
    participant P as Player
    participant G as Game (client)
    participant IM as InputMapper
    participant W as World (core)
    participant CM as CollisionManager
    participant R as Renderer
    participant AM as AudioManager

    P->>G: keyboard events
    G->>IM: handle_event
    G->>IM: build_command(keys)
    IM-->>G: PlayerCommand
    G->>W: update(dt, {LOCAL_PLAYER_ID: cmd})
    W->>W: accumulate dt, run N ticks
    W->>CM: resolve(snakes, food, ...)
    CM-->>W: CollisionResult
    W-->>G: events, scores, game_over
    G->>AM: play_events(world.events)
    G->>R: draw_world / draw_hud / draw_menu / draw_game_over
    R-->>P: pixels
    AM-->>P: sound (if assets present)
```

### Scene state machine

```mermaid
stateDiagram-v2
    [*] --> MENU
    MENU --> PLAY: Enter (world.reset)
    PLAY --> GAME_OVER: all snakes dead<br/>(world.game_over = True)
    GAME_OVER --> MENU: Enter
    MENU --> [*]: Esc
    PLAY --> [*]: Esc
    GAME_OVER --> [*]: Esc
```

### Tick scheduling (simulation vs render)

The simulation tick is decoupled from the render frame rate. The render loop runs at `FPS = 60`; the simulation steps at `tick_hz` (initially `TICK_START_HZ = 8`, ramping to `TICK_MAX_HZ = 16` as the score grows). A `_tick_accumulator` consumes the per-frame `dt`:

```text
each render frame (dt seconds):
    _tick_accumulator += dt
    while _tick_accumulator >= 1 / tick_hz and steps < cap:
        _tick_accumulator -= 1 / tick_hz
        _step()        # advance snakes, resolve collisions
```

A small per-frame cap prevents a "spiral of death" if the host hitches.

---

## Configuration

Every tunable lives in [core/config.py](core/config.py). Highlights:

| Constant                  | Default          | Description                                    |
| ------------------------- | ---------------- | ---------------------------------------------- |
| `WIDTH`, `HEIGHT`         | `480 × 520`      | Window size (includes a `HUD_HEIGHT = 40` band).|
| `CELL_SIZE`               | `20`             | Grid cell side in pixels.                      |
| `FPS`                     | `60`             | Render frame rate.                             |
| `TICK_START_HZ`           | `8.0`            | Simulation rate at game start.                 |
| `TICK_MAX_HZ`             | `16.0`           | Maximum simulation rate.                       |
| `TICK_STEP_HZ`            | `0.5`            | Increment per speed-up threshold.              |
| `SPEED_UP_EVERY_POINTS`   | `5`              | Score interval that triggers a speed-up.       |
| `START_LENGTH`            | `4`              | Initial snake length.                          |
| `START_DIRECTION`         | `(1, 0)`         | Initial heading (right).                       |
| `WALL_WRAP`               | `False`          | If `True`, edges wrap instead of killing.      |
| `LCD_BG`, `LCD_FG`        | LCD palette      | Background and foreground (pixel) colors.      |
| `EAT_SOUND`, `DEATH_SOUND`| `"eat.wav"` etc. | Filenames looked up under `assets/sounds/`.    |
| `EVENT_*`                 | strings          | Domain event identifiers used across layers.   |

To make the game wrap around like a torus instead of dying at walls, set `WALL_WRAP = True` in `core/config.py`.

---

## Multiplayer Readiness

Although the game is single-player today, the core is shaped for multiplayer:

- `World.snakes: dict[PlayerId, Snake]` — keyed by player id.
- `World.update(dt, commands_by_player_id: dict[PlayerId, PlayerCommand])` — already accepts multiple commands per frame.
- `scores`, `alive` are also per-player dicts.
- `PlayerCommand` is a `frozen` dataclass of bools — trivially serializable for network transport.
- `CollisionManager` already handles head-vs-other-snake via `_other_snakes`.

What is still missing to go multiplayer:

1. Per-player spawn offsets in `World.spawn_player`.
2. Per-player food rules (shared food vs per-player food).
3. Last-snake-standing game-over semantics.
4. Networking layer (serialize `PlayerCommand`, sync state).
5. Multi-player HUD.
6. Lobby scene.
7. Per-player `InputMapper` with distinct key sets for local two-player.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full architecture document.

---

## Development

### Quick logic smoke test (no display)

```bash
SDL_VIDEODRIVER=dummy python - <<'PY'
import os, random
os.environ["SDL_VIDEODRIVER"] = "dummy"
random.seed(0)
import pygame as pg; pg.init()
from core.world import World
from core.commands import PlayerCommand
from core import config as C

w = World(); w.reset()
print("head:", w.snakes[C.LOCAL_PLAYER_ID].head(), "food:", w.food.cell)
for _ in range(300):
    w.update(1/60, {C.LOCAL_PLAYER_ID: PlayerCommand()})
    if w.game_over: break
print("game_over:", w.game_over, "events:", w.events)
PY
```

Expected: with the snake walking straight to the right wall and no input, `game_over` becomes `True` and `events` ends with `['snake_died', 'game_over']`.

### Architectural invariants

- `core/` must never import `pygame.draw`, `pygame.mixer`, `pygame.event`, `pygame.key`, or `pygame.display`. Verify:
  ```bash
  grep -REn "pygame\.(draw|mixer|event|key|display)|pg\.(draw|mixer|event|key|display)" core/
  ```
  Should print nothing.
- Magic numbers must live in `core/config.py`. Constants like screen size, tick rates, colors, font sizes, and event names are all centralized there.
- Scenes must use the `SceneState` enum — no raw `"menu"` / `"play"` strings.

---

## License

This is an educational reimplementation of the classic Nokia 3310 Snake game. No assets from the original game are bundled.
