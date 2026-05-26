"""Game orchestrator: pygame init, main loop, scene state machine."""

from __future__ import annotations

import pygame as pg

from client.audio import load_sounds
from client.audio_manager import AudioManager
from client.controls import InputMapper
from client.renderer import Renderer
from core import config as C
from core.scene import SceneState
from core.world import World


class Game:
    def __init__(self) -> None:
        pg.mixer.pre_init(
            C.AUDIO_FREQUENCY, C.AUDIO_SIZE, C.AUDIO_CHANNELS, C.AUDIO_BUFFER
        )
        pg.init()
        try:
            pg.mixer.init()
        except pg.error:
            # Fall back to a silent driver if no audio device is available.
            import os

            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
            try:
                pg.mixer.init()
            except pg.error:
                pass

        self.screen: pg.Surface = pg.display.set_mode((C.WIDTH, C.HEIGHT))
        pg.display.set_caption("Snake")
        self.clock: pg.time.Clock = pg.time.Clock()
        self.running: bool = True

        self.font: pg.font.Font = pg.font.SysFont(
            C.FONT_NAME, C.FONT_SIZE_SMALL, bold=True
        )
        self.big: pg.font.Font = pg.font.SysFont(
            C.FONT_NAME, C.FONT_SIZE_LARGE, bold=True
        )
        self.renderer = Renderer(
            self.screen, fonts={"small": self.font, "big": self.big}
        )

        self.scene: SceneState = SceneState.MENU
        self.world = World()
        self.input_mapper = InputMapper()

        self.sounds = load_sounds(C.SOUND_PATH)
        self.audio = AudioManager(self.sounds)

        self.hi_score: int = 0

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(C.FPS) / 1000.0
            self._handle_events()
            self._update(dt)
            self._draw()
        self._quit()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------
    def _handle_events(self) -> None:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                self.running = False
                continue
            if event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE:
                    self.running = False
                    continue
                if event.key in (pg.K_RETURN, pg.K_KP_ENTER):
                    self._advance_scene()
                    continue
            if self.scene is SceneState.PLAY:
                self.input_mapper.handle_event(event)

    def _advance_scene(self) -> None:
        if self.scene is SceneState.MENU:
            self.world.reset()
            self.scene = SceneState.PLAY
        elif self.scene is SceneState.GAME_OVER:
            self.scene = SceneState.MENU

    def _update(self, dt: float) -> None:
        if self.scene is not SceneState.PLAY:
            return
        keys = pg.key.get_pressed()
        cmd = self.input_mapper.build_command(keys)
        commands = {C.LOCAL_PLAYER_ID: cmd}
        self.world.update(dt, commands)
        self.audio.play_events(self.world.events)
        if self.world.game_over:
            score = self.world.scores.get(C.LOCAL_PLAYER_ID, 0)
            if score > self.hi_score:
                self.hi_score = score
            self.scene = SceneState.GAME_OVER

    def _draw(self) -> None:
        self.renderer.clear()
        if self.scene is SceneState.MENU:
            self.renderer.draw_menu()
        elif self.scene is SceneState.PLAY:
            self.renderer.draw_world(self.world)
            self.renderer.draw_hud(
                self.world.scores.get(C.LOCAL_PLAYER_ID, 0), self.hi_score
            )
        elif self.scene is SceneState.GAME_OVER:
            self.renderer.draw_world(self.world)
            self.renderer.draw_hud(
                self.world.scores.get(C.LOCAL_PLAYER_ID, 0), self.hi_score
            )
            self.renderer.draw_game_over(
                self.world.scores.get(C.LOCAL_PLAYER_ID, 0)
            )
        pg.display.flip()

    def _quit(self) -> None:
        self.audio.stop_all()
        pg.quit()
