"""
Distraction Defender — Main Orchestrator
Detection runs in a background thread so the display loop never blocks.
"""

import time
import threading
import cv2
from detection.face_tracker import FaceTracker
from detection.window_monitor import WindowMonitor
from detection.idle_monitor import IdleMonitor
from annoyance.popups import PopupManager
from annoyance.sounds import SoundManager
from turret.turret_client import TurretClient

# ── CONFIG ────────────────────────────────────────────────────────────────────
CAMERA_INDEX        = 0       # try 1 if webcam doesn't open
DISTRACTION_TIMEOUT = 3.0     # seconds distracted before first trigger
RETRIGGER_INTERVAL  = 8.0     # seconds between popup bursts if still distracted
IDLE_TIMEOUT        = 30.0    # seconds of no mouse/keyboard = distracted
DETECTION_INTERVAL  = 1       # run face detection every N frames

FRAME_WIDTH  = 480
FRAME_HEIGHT = 360

ESP32_COM_PORT  = "COM3"      # change to your ESP32's COM port
ESP32_BAUD_RATE = 115200
TURRET_ENABLED  = True

BLOCKED_APPS = [
    "youtube", "netflix", "twitch", "reddit", "twitter", "x.com",
    "instagram", "facebook", "tiktok", "discord", "steam",
    "spotify", "vlc", "movies", "prime video",
]
# ─────────────────────────────────────────────────────────────────────────────


class DistractionDefender:
    def __init__(self):
        self.face_tracker   = FaceTracker()
        self.window_monitor = WindowMonitor(blocked_apps=BLOCKED_APPS)
        self.idle_monitor   = IdleMonitor(idle_threshold=IDLE_TIMEOUT)
        self.popup_manager  = PopupManager()
        self.sound_manager  = SoundManager()
        self.turret         = TurretClient(ESP32_COM_PORT, ESP32_BAUD_RATE) if TURRET_ENABLED else None

        self.running          = True
        self.distracted_since = None
        self.last_trigger_at  = None

        self.popup_manager.set_on_all_closed(self._on_all_popups_dismissed)

        self._latest_frame = None
        self._frame_lock   = threading.Lock()
        self._face_data    = {"face_detected": False, "looking_away": False,
                              "face_norm_x": 0.5, "face_norm_y": 0.5, "face_rect": None}
        self._window_data  = {"active_window": "", "is_blocked": False}
        self._idle_data    = {"is_idle": False, "idle_seconds": 0}
        self._result_lock  = threading.Lock()

    # ── Callbacks ─────────────────────────────────────────────────────────────

    def _on_all_popups_dismissed(self):
        print("[✓] All popups dismissed — stopping sound")
        self.sound_manager.stop()

    # ── Distraction logic ─────────────────────────────────────────────────────

    def _check_distracted(self, face_data, window_data, idle_data):
        reasons = []
        if not face_data["face_detected"]:
            reasons.append("No face detected")
        elif face_data["looking_away"]:
            reasons.append("Looking away from screen")
        if window_data["is_blocked"]:
            reasons.append(window_data.get("reason") or f"Blocked: {window_data['active_window'][:40]}")
        if idle_data["is_idle"]:
            reasons.append(f"Idle for {idle_data['idle_seconds']:.0f}s")
        return len(reasons) > 0, reasons

    def _trigger(self, reasons):
        now = time.time()
        self.last_trigger_at = now
        print(f"[!] TRIGGERING — reasons: {reasons}")
        self.popup_manager.trigger(reasons)
        self.sound_manager.play_annoying()

    # ── Detection thread ──────────────────────────────────────────────────────

    def _detection_loop(self):
        frame_count = 0
        while self.running:
            with self._frame_lock:
                frame = self._latest_frame
            if frame is None:
                time.sleep(0.01)
                continue

            frame_count += 1

            if frame_count % DETECTION_INTERVAL == 0:
                face_data = self.face_tracker.analyze(frame)
            else:
                with self._result_lock:
                    face_data = self._face_data

            window_data = self.window_monitor.check()
            idle_data   = self.idle_monitor.check()

            with self._result_lock:
                self._face_data   = face_data
                self._window_data = window_data
                self._idle_data   = idle_data

            # Turret tracks continuously
            if self.turret and face_data["face_detected"]:
                self.turret.send_tracking(
                    face_data["face_norm_x"],
                    face_data["face_norm_y"],
                )

            distracted, reasons = self._check_distracted(face_data, window_data, idle_data)
            now = time.time()

            if distracted:
                if self.distracted_since is None:
                    self.distracted_since = now
                elapsed     = now - self.distracted_since
                since_last  = (now - self.last_trigger_at) if self.last_trigger_at else float("inf")
                if elapsed >= DISTRACTION_TIMEOUT and since_last >= RETRIGGER_INTERVAL:
                    self._trigger(reasons)
            else:
                self.distracted_since = None

            time.sleep(0.01)

    # ── Display loop ──────────────────────────────────────────────────────────

    def run(self):
        cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
        if not cap.isOpened():
            raise RuntimeError("Could not open webcam — try changing CAMERA_INDEX")

        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
        cap.set(cv2.CAP_PROP_FPS, 30)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        det_thread = threading.Thread(target=self._detection_loop, daemon=True)
        det_thread.start()

        # Global hotkeys — work even when popups steal focus
        if self.turret:
            from pynput import keyboard as kb
            def on_press(key):
                try:
                    if   key.char == 'w': self.turret.adjust_offset(tilt_delta=-5)
                    elif key.char == 's': self.turret.adjust_offset(tilt_delta=+5)
                    elif key.char == 'a': self.turret.adjust_offset(pan_delta=-5)
                    elif key.char == 'd': self.turret.adjust_offset(pan_delta=+5)
                    elif key.char == 'c': self.turret.reset_offset(); print("[Turret] Offset reset")
                except AttributeError:
                    pass
            kb.Listener(on_press=on_press, daemon=True).start()

        print("[Distraction Defender] Running — press Q in webcam window to quit")
        print("[Turret] W/S = tilt up/down  |  A/D = pan left/right  |  C = reset")

        while self.running:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.01)
                continue

            with self._frame_lock:
                self._latest_frame = frame.copy()

            with self._result_lock:
                face_data   = self._face_data
                window_data = self._window_data

            annoying = self.popup_manager.open_count() > 0

            debug_frame  = self.face_tracker.draw_debug(frame, face_data)
            status_color = (0, 0, 255) if annoying else (0, 255, 0)
            cv2.putText(debug_frame,
                        f"DISTRACTED ({self.popup_manager.open_count()} popups)" if annoying else "FOCUSED",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, status_color, 2)

            if window_data["is_blocked"]:
                cv2.putText(debug_frame,
                            f"Bad app: {window_data['active_window'][:30]}",
                            (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 100, 255), 2)

            cv2.imshow("Distraction Defender", debug_frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                self.running = False
                break

        cap.release()
        cv2.destroyAllWindows()
        self.sound_manager.stop()
        self.popup_manager.close_all()
        if self.turret:
            self.turret.close()
        print("[Distraction Defender] Stopped")


if __name__ == "__main__":
    app = DistractionDefender()
    app.run()
