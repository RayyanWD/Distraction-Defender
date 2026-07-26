# 🔫 Distraction Defender

A procrastination punishment system using computer vision, obnoxious popups, and a face-tracking water turret.

## How It Works

| Signal | Detection method |
|--------|-----------------|
| Face not visible | OpenCV Haar cascade |
| Looking away | Eye cascade inside face ROI |
| Blocked website open | Active window title matching |
| Mouse/keyboard idle | pynput global listener |

Stay distracted for **3 seconds** → 3 popups spawn + annoying sound starts.  
Stay distracted → 3 more popups every 8 seconds (up to 9 total).  
Sound only stops once **every popup is manually dismissed**.  
ESP32 turret tracks your face the entire time.

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Add media files
```
annoyance/
├── annoying.mp3        ← your sound file (.mp3, .wav, or .ogg)
└── memes/
    ├── meme1.jpg       ← popup images (.jpg, .png, .gif)
    └── meme2.png
```

### 3. Configure
Edit the top of `main.py`:
```python
ESP32_COM_PORT = "COM3"       # your ESP32's COM port (Device Manager → Ports)
DISTRACTION_TIMEOUT = 3.0     # seconds before first trigger
RETRIGGER_INTERVAL  = 8.0     # seconds between popup bursts
IDLE_TIMEOUT        = 30.0    # seconds idle before flagged
```

To add more blocked sites/apps, edit `BLOCKED_APPS` in `main.py` or `BLOCKED_SITES` in `detection/window_monitor.py`.

### 4. Flash the ESP32
- Open `firmware/turret.ino` in Arduino IDE
- Add board URL: `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
- Install library: **ESP32Servo** (Tools → Manage Libraries)
- Board: **ESP32 Dev Module**
- Flash and note the COM port from Device Manager

### 5. Wire the servos
```
GPIO 15 → Pan  servo signal (X axis)
GPIO 2  → Tilt servo signal (Y axis)
GND     → servo GND (both)
5V/VIN  → servo power (both)
```

### 6. Run
```bash
python main.py
```

---

## Turret Controls
Keys work globally — even when popups are covering your screen.

| Key | Action |
|-----|--------|
| `W` | Tilt up 5° |
| `S` | Tilt down 5° |
| `A` | Pan left 5° |
| `D` | Pan right 5° |
| `C` | Reset offset |
| `Q` | Quit (webcam window focused) |

---

## 3D Printed Parts

The `cad/` folder contains 9 STL files for the turret enclosure and mounting hardware. Open them in PrusaSlicer, Cura, or Windows 3D Viewer before printing.

---

## Project Structure
```
distraction-defender/
├── main.py                        # Orchestrator & config
├── requirements.txt
├── README.md
├── .gitignore
├── detection/
│   ├── face_tracker.py            # OpenCV face + gaze detection
│   ├── window_monitor.py          # Active window / blocked site checker
│   └── idle_monitor.py            # Mouse/keyboard idle tracker
├── annoyance/
│   ├── popups.py                  # Popup manager (tkinter)
│   ├── sounds.py                  # Sound manager (pygame)
│   ├── annoying.mp3               # ← add your own (gitignored)
│   └── memes/                     # ← add your own images (gitignored)
├── turret/
│   └── turret_client.py           # Serial client → ESP32
├── firmware/
│   └── turret.ino                 # ESP32 Arduino firmware
└── cad/
    ├── Part Studio 1 - Part 1.stl
    ├── Part Studio 1 - Part 2.stl
    └── ...                        # 9 STL files for turret housing
```

---

## Tuning

### Turret tracking (`turret/turret_client.py`)
```python
EMA_ALPHA     = 0.2   # smoothing: lower = smoother, higher = more responsive
DEAD_ZONE     = 2     # degrees: ignore movements smaller than this
SENSITIVITY_X = 3.5   # pan amplification
SENSITIVITY_Y = 1.2   # tilt amplification
TILT_MIN, TILT_MAX = 0, 45   # adjust if turret points too high/low
```

### Detection sensitivity (`detection/face_tracker.py`)
```python
NO_EYES_THRESHOLD = 3   # frames without eyes before "looking away" triggers
NO_FACE_THRESHOLD = 3   # frames without face before "no face" triggers
```
