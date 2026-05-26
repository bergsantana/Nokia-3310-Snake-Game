# ARCHITECTURE

Project: `snake-game` (Nokia 3310 Snake, pygame)

## 1. Purpose

This document describes the architecture of the project.

Scope:
- Python code in `core/`, `client/`, and `main.py`
- Documentation in `docs/`
- Assets in `assets/`

The game is single-player. The architecture mirrors
`asteroids_multiplayer_game/` so future multiplayer work can follow the
same conventions.

## 2. Repository Structure

```text
snake-game/
├── assets/
│   └── sounds/                 # eat.wav, game_over.wav (optional)
├── client/
│   ├── __init__.py
│   ├── audio.py
│   ├── audio_manager.py
│   ├── controls.py
│   ├── game.py
│   └── renderer.py
├── core/
│   ├── __init__.py
│   ├── collisions.py
│   ├── commands.py
│   ├── config.py
│   ├── entities.py
│   ├── scene.py
│   ├── utils.py
│   └── world.py
├── docs/
│   └── ARCHITECTURE.md
├── main.py
└── requirements.txt
```

Audio files expected under `assets/sounds/` (all optional):
- `eat.wav`
- `game_over.wav`

If a file is missing, the corresponding `SoundPack` slot is `None` and
`AudioManager` silently no-ops for that event.

## 3. Responsibilities by File

### `main.py`

Entry point.

- Imports `Game` from `client.game`.
- Runs `Game().run()`.

### `client/game.py`

Orchestrates the game loop, scenes, and pygame integration.

- pygame and mixer initialization (with dummy-driver fallback).
- Window, clock, and font creation.
- Scene control (`MENU`, `PLAY`, `GAME_OVER`).
- Event reading and game exit (`Esc`, `QUIT`, `Enter` for scene
  transitions).
- Uses `InputMapper` to convert input into `PlayerCommand`.
- Calls `World.update(dt, commands)`.
- Draws menu, game over, and world via `Renderer`.
- Plays audio based on `world.events` via `AudioManager`.
- Tracks an in-memory `hi_score`.

### `client/renderer.py`

Client-side rendering using the Nokia LCD palette.

- Screen clearing (LCD background).
- Scene drawing (`menu`, `game_over`).
- World drawing: faint grid, snake segments, food.
- HUD drawing: `SCORE` and `HI` plus separator line.

### `client/controls.py`

Local input mapping to player commands.

- `InputMapper` class.
- Captures `KEYDOWN` events for arrows / WASD.
- Buffers at most one pending turn per frame.
- Builds a `PlayerCommand`. Esc / Enter are NOT consumed here — they
  belong to scene control in `Game`.

### `client/audio.py`

Sound effect loading.

- `SoundPack` dataclass with `pg.mixer.Sound | None` slots.
- `load_sounds(base_path)` tolerates missing files.

### `client/audio_manager.py`

Event-driven sound playback.

- `play_events(events)` maps event-name constants from `core.config` to
  `SoundPack` slots.
- Never touches world state directly.

### `core/world.py`

Core game rules (`World`).

- Game state: `snakes`, `food`, `scores`, `alive`, `tick_hz`, `events`,
  `game_over`.
- Player spawning and food respawning.
- Command application by `player_id`.
- Fixed-step simulation tick decoupled from FPS via accumulator.
- Collision resolution delegated to `CollisionManager`.
- Scoring, death, speed-up, and game-over rules.
- Domain event generation in `world.events`.

### `core/entities.py`

Game entities based on `pygame.sprite.Sprite`.

- `Snake`: `body: deque[Cell]`, `direction`, `pending_direction`,
  `pending_growth`, `alive`. Methods: `request_turn` (rejects 180°),
  `advance`, `grow`, `head`, `iter_cells`, `occupies`.
- `Food`: `cell`, `rect`.

### `core/collisions.py`

Collision rules.

- `CollisionResult` dataclass aggregating `events`, `score_deltas`,
  `snake_deaths`, `foods_to_respawn`.
- `CollisionManager.resolve(snakes, food, cols, rows, wall_wrap)`
  checks wall, self, other-snake (multiplayer-ready) and food.

### `core/commands.py`

Player intent contract.

- Immutable `@dataclass(frozen=True, slots=True) PlayerCommand`.
- Flags: `turn_up`, `turn_down`, `turn_left`, `turn_right`.

### `core/scene.py`

- `SceneState` Enum: `MENU`, `PLAY`, `GAME_OVER`.

### `core/utils.py`

Math and grid helpers.

- `Vec` alias (`pygame.math.Vector2`).
- `Cell` type alias.
- `cell_to_pixel`, `wrap_cell`, `opposite`, `random_empty_cell`.

### `core/config.py`

Central game configuration.

- Screen, FPS, HUD band size.
- Grid dimensions (`COLS`, `ROWS`, `CELL_SIZE`).
- Tick rate parameters (`TICK_START_HZ`, `TICK_MAX_HZ`, `TICK_STEP_HZ`,
  `SPEED_UP_EVERY_POINTS`).
- Snake initial state (length, direction, head cell, `WALL_WRAP`).
- Player IDs.
- Colors (Nokia LCD palette).
- Font and rendering parameters.
- Audio mixer parameters and sound filenames.
- Asset paths.
- Domain event identifier constants (`EVENT_ATE_FOOD`,
  `EVENT_SNAKE_DIED`, `EVENT_GAME_OVER`).

### `docs/`

Project documentation. Contains this document.

### `assets/`

Static resources. `assets/sounds/` is the lookup root for `SoundPack`.

## 4. Module Dependencies

Main import flow:

- `main.py` → `client.game`
- `client.game` → `client.audio`, `client.audio_manager`,
  `client.controls`, `client.renderer`, `core.config`, `core.scene`,
  `core.world`
- `client.controls` → `core.commands`, `core.utils`
- `client.audio` → `core.config`
- `client.audio_manager` → `client.audio`, `core.config`
- `client.renderer` → `core.config`, `core.entities`, `core.scene`,
  `core.utils`
- `core.world` → `core.collisions`, `core.commands`, `core.config`,
  `core.entities`, `core.utils`
- `core.collisions` → `core.config`, `core.entities`, `core.utils`
- `core.entities` → `core.config`, `core.utils`
- `core.utils` → `core.config`

Architectural rules:
- Allowed direction: `client/ → core/`. Never the reverse.
- No circular imports.

## 5. Architectural Notes

The `core/` ↔ `client/` separation is enforced:
- `client/` concentrates pygame integration for input, rendering, and
  audio (`pg.event`, `pg.key`, `pg.draw`, `pg.font`, `pg.mixer`,
  `pg.display`).
- `core/` concentrates rules, game state, and entities. Pygame usage in
  `core/` is limited to `pg.math.Vector2`, `pg.sprite.Sprite`,
  `pg.sprite.Group`, and `pg.Rect` — matching the reference project's
  coupling profile.
- Communication out of `core/` happens via the `events: list[str]`
  populated each frame and consumed by `AudioManager` (and potentially
  other listeners).
- Simulation is tick-based and decoupled from render FPS. The render
  loop runs at `FPS = 60`; the simulation steps at `tick_hz` (8 → 16
  Hz) driven by an accumulator that consumes the per-frame `dt`.
- Scene state is held by an `Enum` (`SceneState`); no raw strings.

## 6. Quality Analysis

### 6.1 Cohesion

Strengths:
- `config.py` is constants only — single responsibility.
- `commands.py` is a pure dataclass with no behavior.
- `Snake` and `Food` each have a clear, narrow focus.
- `CollisionManager` owns all collision logic; `World` only folds the
  result.
- `AudioManager` listens to events; it never reads world state.

Areas for improvement:
- `Game._draw` has a small dispatch per scene; could grow into a
  dispatch dict if more scenes are added.

### 6.2 Coupling

Main caveat: `core/` still depends on pygame primitives
(`pg.sprite.Sprite`, `pg.sprite.Group`, `pg.Rect`,
`pg.math.Vector2`). This intentionally mirrors the reference project so
that future multiplayer work can reuse the same patterns. `core/` does
NOT touch `pg.draw`, `pg.mixer`, `pg.event`, `pg.key`, or `pg.display`.

Other notes:
- Global `C.` import for config is used throughout (no DI), again
  mirroring the reference project.
- `Renderer` does not require `isinstance` chains: only two entity
  types exist (`Snake`, `Food`), each with a dedicated draw method.

### 6.3 Maintainability

Strengths:
- All tunables live in `core/config.py`. No magic numbers leak into
  the rest of the code.
- Event identifiers are named constants (`EVENT_ATE_FOOD`,
  `EVENT_SNAKE_DIED`, `EVENT_GAME_OVER`) rather than raw strings.
- Tick scheduling is centralized in `World.update`.

Known limitations:
- The simulation cap of `max_steps_per_frame = 4` is a local literal
  in `World.update`; could be promoted to `config.py` if it becomes a
  knob.

### 6.4 Readability

Strengths:
- Descriptive names: `request_turn`, `advance`, `spawn_food`,
  `_apply_result`.
- Type hints on public signatures.
- Consistent `_method` prefix for private helpers.
- `SceneState` Enum instead of magic strings.

## 7. Multiplayer Preparation

### 7.1 What is already in place

- `World.update(dt, commands_by_player_id: dict[PlayerId, PlayerCommand])`
  accepts multiple players by design.
- `World.snakes: dict[PlayerId, Snake]` indexed by player_id.
- `scores: dict[PlayerId, int]` and `alive: dict[PlayerId, bool]` are
  per-player.
- `CollisionManager` already checks head-vs-other-snakes via
  `_other_snakes`.
- `PlayerCommand` is a `frozen` dataclass of bools — trivially
  serializable for networking.
- core/client separation is enforced.

### 7.2 What needs to change

Required work before multiplayer:

1. **Per-player spawn offsets** — `spawn_player()` currently uses the
   single `START_HEAD_CELL`. Add a per-slot starting position table.
2. **Per-player food sharing rules** — decide whether multiple snakes
   share one food or each has their own. Multi-food support would
   require turning `World.food` into a `dict[PlayerId, Food]` or a
   `list[Food]`.
3. **Game-over semantics** — currently the game ends when all snakes
   are dead. Multiplayer may want "last snake standing" rules.
4. **Networking** — serialize `PlayerCommand` (send) and `World` state
   (sync between clients).
5. **Multi-player HUD** — display score for each player.
6. **Lobby** — a waiting scene before the game starts.
7. **Per-player input mapping** — second `InputMapper` instance with a
   different key set for local two-player.
