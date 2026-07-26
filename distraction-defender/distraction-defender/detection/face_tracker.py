"""
Face & Gaze Tracker — OpenCV Haar cascade face + eye detection.
"""

import cv2
import numpy as np
import os

CASCADE_DIR = cv2.data.haarcascades

NO_EYES_THRESHOLD = 3
NO_FACE_THRESHOLD = 3


class FaceTracker:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(
            os.path.join(CASCADE_DIR, "haarcascade_frontalface_default.xml")
        )
        self.eye_cascade = cv2.CascadeClassifier(
            os.path.join(CASCADE_DIR, "haarcascade_eye.xml")
        )
        self._no_eyes_count = 0
        self._no_face_count = 0

    def analyze(self, frame: np.ndarray) -> dict:
        fh, fw = frame.shape[:2]

        # Resize for faster detection
        target_w = 320
        scale    = target_w / fw
        small    = cv2.resize(frame, (target_w, int(fh * scale)))
        gray     = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        gray     = cv2.equalizeHist(gray)

        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=4, minSize=(30, 30)
        )

        if len(faces) == 0:
            self._no_face_count += 1
            self._no_eyes_count += 1
            face_detected = self._no_face_count < NO_FACE_THRESHOLD
            print(f"[FaceTracker] No face ({self._no_face_count}/{NO_FACE_THRESHOLD})")
            return {
                "face_detected": face_detected,
                "looking_away":  False,
                "face_norm_x":   0.5,
                "face_norm_y":   0.5,
                "face_rect":     None,
                "eyes":          [],
            }

        self._no_face_count = 0

        fx, fy, fww, fhh = max(faces, key=lambda r: r[2] * r[3])

        roi  = gray[fy: fy + fhh, fx: fx + fww]
        eyes = self.eye_cascade.detectMultiScale(
            roi, scaleFactor=1.1, minNeighbors=3, minSize=(15, 15)
        )

        if len(eyes) < 1:
            self._no_eyes_count += 1
        else:
            self._no_eyes_count = 0

        looking_away = self._no_eyes_count >= NO_EYES_THRESHOLD

        inv   = 1.0 / scale
        fx_o  = int(fx  * inv)
        fy_o  = int(fy  * inv)
        fww_o = int(fww * inv)
        fhh_o = int(fhh * inv)
        cx    = fx_o + fww_o // 2
        cy    = fy_o + fhh_o // 2

        eyes_orig = [(int(ex*inv), int(ey*inv), int(ew*inv), int(eh*inv))
                     for (ex, ey, ew, eh) in eyes]

        print(f"[FaceTracker] Face ✓  Eyes: {len(eyes)}  "
              f"no_eyes: {self._no_eyes_count}  away: {looking_away}")

        return {
            "face_detected": True,
            "looking_away":  looking_away,
            "face_norm_x":   cx / fw,
            "face_norm_y":   cy / fh,
            "face_rect":     (fx_o, fy_o, fww_o, fhh_o),
            "eyes":          eyes_orig,
        }

    def draw_debug(self, frame: np.ndarray, face_data: dict) -> np.ndarray:
        out = frame.copy()
        if face_data.get("face_rect") is None:
            cv2.putText(out, "No face", (10, 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            return out

        fx, fy, fw, fh = face_data["face_rect"]
        color = (0, 0, 255) if face_data["looking_away"] else (0, 255, 0)
        cv2.rectangle(out, (fx, fy), (fx + fw, fy + fh), color, 2)

        for (ex, ey, ew, eh) in face_data.get("eyes", []):
            cv2.rectangle(out, (fx+ex, fy+ey), (fx+ex+ew, fy+ey+eh), (255, 200, 0), 1)

        label = "LOOKING AWAY" if face_data["looking_away"] else f"Eyes: {len(face_data.get('eyes', []))}"
        cv2.putText(out, label, (fx, fy - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
        return out
