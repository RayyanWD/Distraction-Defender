"""
Sound Manager — plays annoying looping audio when distracted.
Supports mp3, wav, ogg. Drop file at annoyance/annoying.mp3
"""

import time
from pathlib import Path

try:
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    PYGAME_AVAILABLE = True
except Exception:
    PYGAME_AVAILABLE = False
    print("[SoundManager] pygame not available — using Windows beep fallback")

SOUND_DIR = Path(__file__).parent
SOUND_CANDIDATES = [
    SOUND_DIR / "annoying.mp3",
    SOUND_DIR / "annoying.wav",
    SOUND_DIR / "annoying.ogg",
]


def _find_sound_file():
    for path in SOUND_CANDIDATES:
        if path.exists():
            return path
    return None


class SoundManager:
    def __init__(self):
        self._playing    = False
        self._sound_file = _find_sound_file()
        self._loaded     = False

        if self._sound_file:
            print(f"[SoundManager] Using: {self._sound_file.name}")
            self._preload()
        else:
            print("[SoundManager] No sound file — drop annoying.mp3 into annoyance/")

    def _preload(self):
        if not PYGAME_AVAILABLE:
            return
        try:
            pygame.mixer.music.load(str(self._sound_file))
            self._loaded = True
            print("[SoundManager] Audio preloaded ✓")
        except Exception as e:
            print(f"[SoundManager] Preload failed: {e}")

    def play_annoying(self):
        if self._playing:
            return
        self._playing = True
        if PYGAME_AVAILABLE and self._loaded:
            self._play_pygame()
        else:
            self._play_beep_loop()

    def stop(self):
        self._playing = False
        if PYGAME_AVAILABLE:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass

    def _play_pygame(self):
        try:
            pygame.mixer.music.play(loops=-1)
            while self._playing:
                time.sleep(0.1)
            pygame.mixer.music.stop()
        except Exception as e:
            print(f"[SoundManager] Error: {e}")
            self._play_beep_loop()

    def _play_beep_loop(self):
        try:
            import winsound
            beeps = [(1200, 150), (800, 150), (1500, 100), (700, 200)]
            while self._playing:
                for freq, dur in beeps:
                    if not self._playing:
                        break
                    winsound.Beep(freq, dur)
        except Exception as e:
            print(f"[SoundManager] Beep error: {e}")
