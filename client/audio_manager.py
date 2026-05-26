"""Event-driven audio playback.

Consumes the per-frame `world.events` list and triggers `SoundPack`
playback. Never touches world state directly.
"""

from __future__ import annotations

from client.audio import SoundPack
from core import config as C


class AudioManager:
    def __init__(self, sounds: SoundPack) -> None:
        self.sounds = sounds

    def play_events(self, events: list[str]) -> None:
        for event in events:
            sound = self._sound_for(event)
            if sound is not None:
                sound.play()

    def stop_all(self) -> None:
        for sound in (self.sounds.eat, self.sounds.game_over):
            if sound is not None:
                sound.stop()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------
    def _sound_for(self, event: str):
        if event == C.EVENT_ATE_FOOD:
            return self.sounds.eat
        if event == C.EVENT_GAME_OVER:
            return self.sounds.game_over
        return None
