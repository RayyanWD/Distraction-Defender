"""
Window Monitor — detects blocked websites and apps on Windows.
"""

import time
import psutil

try:
    import pygetwindow as gw
    PYGETWINDOW_AVAILABLE = True
except ImportError:
    PYGETWINDOW_AVAILABLE = False
    print("[WindowMonitor] pygetwindow not found — window monitoring disabled")

BLOCKED_SITES = [
    "youtube", "youtu.be", "netflix", "twitch", "tiktok", "vimeo",
    "dailymotion", "hulu", "disney+", "prime video", "crunchyroll",
    "reddit", "twitter", "x.com", "instagram", "facebook", "snapchat",
    "linkedin", "tumblr", "pinterest", "threads",
    "discord", "whatsapp", "telegram", "messenger",
    "steam", "epic games", "roblox",
    "buzzfeed", "9gag", "imgur",
]

BLOCKED_PROCESSES = [
    "discord.exe", "steam.exe", "steamwebhelper.exe",
    "spotify.exe", "epicgameslauncher.exe",
    "robloxplayerbeta.exe", "vlc.exe",
]


class WindowMonitor:
    def __init__(self, blocked_apps: list = None):
        extra = [a.lower() for a in (blocked_apps or [])]
        self.blocked_keywords = list(set(BLOCKED_SITES + extra))
        self.blocked_procs    = [p.lower() for p in BLOCKED_PROCESSES]
        self._cache      = {"active_window": "", "is_blocked": False, "reason": ""}
        self._cache_time = 0
        self._cache_ttl  = 0.5

    def check(self) -> dict:
        now = time.time()
        if now - self._cache_time < self._cache_ttl:
            return self._cache

        self._cache_time = now
        title   = self._get_active_window_title()
        blocked, reason = self._is_blocked(title)

        self._cache = {"active_window": title, "is_blocked": blocked, "reason": reason}

        if blocked:
            print(f"[WindowMonitor] BLOCKED — {reason}  |  '{title[:60]}'")

        return self._cache

    def _is_blocked(self, title: str):
        title_lower = title.lower()
        for kw in self.blocked_keywords:
            if kw in title_lower:
                return True, f"Blocked site: {kw}"
        try:
            for proc in psutil.process_iter(["name"]):
                pname = (proc.info["name"] or "").lower()
                if pname in self.blocked_procs:
                    return True, f"Blocked app: {pname}"
        except Exception:
            pass
        return False, ""

    def _get_active_window_title(self) -> str:
        if not PYGETWINDOW_AVAILABLE:
            return ""
        try:
            win = gw.getActiveWindow()
            return win.title if win else ""
        except Exception:
            return ""
