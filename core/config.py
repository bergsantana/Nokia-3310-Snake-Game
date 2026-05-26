"""Central game configuration (Nokia 3310 Snake).

All tunable constants live here. No magic numbers should appear anywhere
else in the codebase.
"""

import os

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOUND_PATH = os.path.join(BASE_DIR, "assets", "sounds")

# ---------------------------------------------------------------------------
# Screen / loop
# ---------------------------------------------------------------------------
WIDTH = 480
HEIGHT = 520
FPS = 60

# HUD reserved band at the top of the window (in pixels)
HUD_HEIGHT = 40

# ---------------------------------------------------------------------------
# Grid (play area below the HUD)
# ---------------------------------------------------------------------------
CELL_SIZE = 20
COLS = WIDTH // CELL_SIZE
ROWS = (HEIGHT - HUD_HEIGHT) // CELL_SIZE

# ---------------------------------------------------------------------------
# Players
# ---------------------------------------------------------------------------
MAX_PLAYERS = 4
LOCAL_PLAYER_ID = 1

# Per-slot spawn position (head cell) and initial direction.
# Computed below once COLS/ROWS are known.

# Per-slot RGB color (used by the React client for multiplayer rendering;
# the local pygame renderer always uses LCD_FG for player 1).
PLAYER_COLORS: dict[int, tuple[int, int, int]] = {
    1: (15, 56, 15),    # dark olive (classic LCD_FG)
    2: (130, 40, 40),   # red
    3: (40, 60, 130),   # blue
    4: (140, 110, 20),  # amber
}

# ---------------------------------------------------------------------------
# Simulation tick (decoupled from FPS)
# ---------------------------------------------------------------------------
TICK_START_HZ = 5.0
TICK_MAX_HZ = 16.0
TICK_STEP_HZ = 0.5
SPEED_UP_EVERY_POINTS = 5

# ---------------------------------------------------------------------------
# Snake initial state
# ---------------------------------------------------------------------------
START_LENGTH = 4
START_DIRECTION = (1, 0)  # facing right
START_HEAD_CELL = (COLS // 4, ROWS // 2)
WALL_WRAP = False  # authentic Nokia: walls kill

# Per-slot (head_cell, direction) used when spawning multiple players.
# Slot 1 matches the single-player defaults above for back-compat.
START_POSITIONS: dict[int, tuple[tuple[int, int], tuple[int, int]]] = {
    1: ((COLS // 4, ROWS // 2), (1, 0)),     # left, facing right
    2: ((3 * COLS // 4, ROWS // 2), (-1, 0)),  # right, facing left
    3: ((COLS // 2, ROWS // 4), (0, 1)),     # top, facing down
    4: ((COLS // 2, 3 * ROWS // 4), (0, -1)),  # bottom, facing up
}

# ---------------------------------------------------------------------------
# Colors (Nokia LCD palette)
# ---------------------------------------------------------------------------
LCD_BG = (170, 196, 120)
LCD_FG = (15, 56, 15)
GRID_LINE = (160, 186, 110)
BLACK = (0, 0, 0)

# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------
SEGMENT_PADDING = 2
FOOD_PADDING = 5
DRAW_GRID = True
FONT_NAME = "consolas"
FONT_SIZE_SMALL = 18
FONT_SIZE_LARGE = 48

# ---------------------------------------------------------------------------
# Audio
# ---------------------------------------------------------------------------
AUDIO_FREQUENCY = 44100
AUDIO_SIZE = -16
AUDIO_CHANNELS = 2
AUDIO_BUFFER = 512

EAT_SOUND = "eat.wav"
DEATH_SOUND = "game_over.wav"

# ---------------------------------------------------------------------------
# Domain event identifiers (emitted by World, consumed by client layer)
# ---------------------------------------------------------------------------
EVENT_ATE_FOOD = "ate_food"
EVENT_SNAKE_DIED = "snake_died"
EVENT_GAME_OVER = "game_over"
