"""
Turret Client — face tracking via Serial to ESP32.
Packet format: "<pan>,<tilt>\n"

Hotkeys (global, work even with popups open):
  W/S = tilt up/down
  A/D = pan left/right
  C   = reset offset
"""

import serial
import threading
import time

PAN_MIN,  PAN_MAX  = 0, 180
TILT_MIN, TILT_MAX = 0, 45

EMA_ALPHA   = 0.2    # smoothing (0.1 = smooth/slow, 0.4 = fast/jittery)
DEAD_ZONE   = 2      # degrees — skip update if movement smaller than this
SENSITIVITY_X = 3.5
SENSITIVITY_Y = 1.2


class TurretClient:
    def __init__(self, com_port: str, baud_rate: int = 115200):
        self._lock        = threading.Lock()
        self._smooth_x    = 0.5
        self._smooth_y    = 0.5
        self._last_pan    = 90
        self._last_tilt   = 90
        self._pan_offset  = 0
        self._tilt_offset = 0

        try:
            self._serial = serial.Serial(port=com_port, baudrate=baud_rate, timeout=1)
            time.sleep(2)
            self.center()
            print(f"[Turret] Connected on {com_port} @ {baud_rate} baud")
        except serial.SerialException as e:
            self._serial = None
            print(f"[Turret] Could not open {com_port}: {e}")

    def send_tracking(self, norm_x: float, norm_y: float, fire: bool = False):
        # Exponential moving average — smooths jitter
        self._smooth_x = EMA_ALPHA * norm_x + (1 - EMA_ALPHA) * self._smooth_x
        self._smooth_y = EMA_ALPHA * norm_y + (1 - EMA_ALPHA) * self._smooth_y

        # Amplify movement around centre
        cx = (self._smooth_x - 0.5) * SENSITIVITY_X + 0.5
        cy = (self._smooth_y - 0.5) * SENSITIVITY_Y + 0.5
        cx = max(0.0, min(1.0, cx))
        cy = max(0.0, min(1.0, cy))

        pan  = int(PAN_MIN  + (1.0 - cx) * (PAN_MAX  - PAN_MIN)) + self._pan_offset
        tilt = int(TILT_MIN + (1.0 - cy) * (TILT_MAX - TILT_MIN)) + self._tilt_offset
        pan  = max(PAN_MIN,  min(PAN_MAX,  pan))
        tilt = max(TILT_MIN, min(TILT_MAX, tilt))

        # Dead zone — skip if movement too small
        if abs(pan - self._last_pan) < DEAD_ZONE and abs(tilt - self._last_tilt) < DEAD_ZONE:
            return

        self._last_pan  = pan
        self._last_tilt = tilt
        self._send(f"{pan},{tilt}\n".encode())

    def adjust_offset(self, pan_delta: int = 0, tilt_delta: int = 0):
        self._pan_offset  = max(-90, min(90, self._pan_offset  + pan_delta))
        self._tilt_offset = max(-90, min(90, self._tilt_offset + tilt_delta))
        print(f"[Turret] Offset — pan: {self._pan_offset:+d}°  tilt: {self._tilt_offset:+d}°")

    def reset_offset(self):
        self._pan_offset  = 0
        self._tilt_offset = 0

    def center(self):
        mid_pan  = max(PAN_MIN,  min(PAN_MAX,  (PAN_MIN  + PAN_MAX)  // 2 + self._pan_offset))
        mid_tilt = max(TILT_MIN, min(TILT_MAX, (TILT_MIN + TILT_MAX) // 2 + self._tilt_offset))
        self._send(f"{mid_pan},{mid_tilt}\n".encode())

    def close(self):
        if self._serial and self._serial.is_open:
            self.center()
            time.sleep(0.2)
            self._serial.close()
            print("[Turret] Serial port closed")

    def _send(self, data: bytes):
        if not self._serial or not self._serial.is_open:
            return
        try:
            with self._lock:
                self._serial.write(data)
        except serial.SerialException as e:
            print(f"[Turret] Serial write error: {e}")
