"""
Idle Monitor — tracks time since last mouse or keyboard activity.
"""

import time
import threading
from pynput import mouse, keyboard


class IdleMonitor:
    def __init__(self, idle_threshold: float = 30.0):
        self.idle_threshold = idle_threshold
        self._last_activity = time.time()
        self._lock = threading.Lock()
        self._start_listeners()

    def _on_activity(self, *args, **kwargs):
        with self._lock:
            self._last_activity = time.time()

    def _start_listeners(self):
        mouse.Listener(
            on_move=self._on_activity,
            on_click=self._on_activity,
            on_scroll=self._on_activity,
            daemon=True,
        ).start()
        keyboard.Listener(on_press=self._on_activity, daemon=True).start()

    def check(self) -> dict:
        with self._lock:
            idle_seconds = time.time() - self._last_activity
        return {
            "is_idle":      idle_seconds >= self.idle_threshold,
            "idle_seconds": idle_seconds,
        }
