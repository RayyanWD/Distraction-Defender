"""
Popup Manager — spawns always-on-top popups that only close on button press.
3 popups per trigger, stacks up to 9. Sound stops when last popup is dismissed.
Drop images into annoyance/memes/ for image popups.
"""

import tkinter as tk
import threading
import random
import time
from pathlib import Path

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

MESSAGES = [
    "👁️ GET BACK TO WORK",
    "🚨 STOP SLACKING",
    "😤 FOCUS. NOW.",
    "🔥 YOUR DEADLINE IS COMING",
    "💀 YOU ARE WASTING TIME",
    "⚠️ PROCRASTINATION DETECTED",
    "😡 DO THE THING. DO IT NOW.",
    "🤖 YOU DISAPPOINTED THE ALGORITHM",
    "👀 I SAW THAT",
]

MEMES_DIR          = Path(__file__).parent / "memes"
POPUPS_PER_TRIGGER = 3
MAX_POPUPS         = 9


def _load_meme_paths():
    if not MEMES_DIR.exists():
        MEMES_DIR.mkdir(exist_ok=True)
    exts = {".jpg", ".jpeg", ".png", ".gif", ".bmp"}
    return [p for p in MEMES_DIR.iterdir() if p.suffix.lower() in exts]


class PopupManager:
    def __init__(self):
        self._windows       = []
        self._lock          = threading.Lock()
        self._memes         = _load_meme_paths()
        self._cached_photos = {}
        self._root          = None
        self._on_all_closed = None

        self._tk_ready  = threading.Event()
        self._tk_thread = threading.Thread(target=self._run_tk, daemon=True)
        self._tk_thread.start()
        self._tk_ready.wait(timeout=3.0)
        self._preload_images()

        if not self._memes:
            print("[Popups] No images in annoyance/memes/ — text-only")
        else:
            print(f"[Popups] Preloaded {len(self._memes)} meme(s) ✓")

    def _run_tk(self):
        self._root = tk.Tk()
        self._root.withdraw()
        self._root.attributes("-alpha", 0)
        self._tk_ready.set()
        self._root.mainloop()

    def _preload_images(self):
        if not self._memes or not self._root:
            return
        for path in self._memes:
            try:
                if PIL_AVAILABLE:
                    img = Image.open(path)
                    img.thumbnail((360, 260))
                    photo = ImageTk.PhotoImage(img, master=self._root)
                else:
                    photo = tk.PhotoImage(file=str(path), master=self._root)
                    w, h = photo.width(), photo.height()
                    scale = max(1, w // 360, h // 260)
                    if scale > 1:
                        photo = photo.subsample(scale, scale)
                self._cached_photos[str(path)] = photo
            except Exception as e:
                print(f"[Popups] Could not preload {path.name}: {e}")

    def set_on_all_closed(self, callback):
        self._on_all_closed = callback

    def trigger(self, reasons: list):
        if not self._root:
            return
        with self._lock:
            current = len(self._windows)
        slots = max(0, MAX_POPUPS - current)
        count = min(POPUPS_PER_TRIGGER, slots)
        for _ in range(count):
            self._root.after(0, self._spawn_toplevel, reasons)

    def close_all(self):
        if self._root:
            self._root.after(0, self._force_destroy_all)

    def open_count(self) -> int:
        with self._lock:
            return len(self._windows)

    def _on_popup_closed(self, win):
        try:
            win.destroy()
        except Exception:
            pass
        with self._lock:
            self._windows = [w for w in self._windows if w != win]
            remaining = len(self._windows)
        print(f"[Popups] Dismissed — {remaining} remaining")
        if remaining == 0 and self._on_all_closed:
            self._on_all_closed()

    def _spawn_toplevel(self, reasons: list):
        win = tk.Toplevel(self._root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.attributes("-alpha", 0.95)
        win.configure(bg="#1a0000")
        win.protocol("WM_DELETE_WINDOW", lambda: None)

        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()

        if self._cached_photos:
            path_key = str(random.choice(self._memes))
            photo = self._cached_photos.get(path_key)
            if photo:
                lbl = tk.Label(win, image=photo, bg="#1a0000")
                lbl.image = photo
                lbl.pack(pady=(10, 0))

        tk.Label(
            win, text=random.choice(MESSAGES),
            font=("Arial Black", 16, "bold"),
            fg="#ff3333", bg="#1a0000", wraplength=360,
        ).pack(pady=(10, 4))

        tk.Label(
            win, text="\n".join(f"• {r}" for r in reasons[:3]),
            font=("Arial", 10), fg="#ff9999", bg="#1a0000",
            wraplength=360, justify="left",
        ).pack(padx=16)

        tk.Button(
            win, text="I'M FOCUSING NOW ✓",
            command=lambda w=win: self._on_popup_closed(w),
            bg="#ff3333", fg="white",
            font=("Arial", 11, "bold"),
            relief="flat", padx=12, pady=6,
            activebackground="#cc0000",
        ).pack(pady=12)

        win.update_idletasks()
        w = win.winfo_reqwidth()
        h = win.winfo_reqheight()
        x = random.randint(30, max(30, sw - w - 30))
        y = random.randint(30, max(30, sh - h - 30))
        win.geometry(f"+{x}+{y}")

        with self._lock:
            self._windows.append(win)

    def _force_destroy_all(self):
        with self._lock:
            for win in self._windows:
                try:
                    win.destroy()
                except Exception:
                    pass
            self._windows.clear()
