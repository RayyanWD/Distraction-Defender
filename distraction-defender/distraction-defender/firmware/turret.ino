/*
  Distraction Defender — ESP32 Turret Firmware
  ─────────────────────────────────────────────
  Pins:
    GPIO 15 → Pan  servo (X axis)
    GPIO 2  → Tilt servo (Y axis)

  Protocol (USB Serial, 115200 baud):
    Receives: "<pan>,<tilt>\n"   (0–180 degrees each)

  Setup:
    1. Arduino IDE → Preferences → add board URL:
       https://espressif.github.io/arduino-esp32/package_esp32_index.json
    2. Tools → Manage Libraries → install: ESP32Servo
    3. Board: ESP32 Dev Module
    4. Flash via USB
*/

#include <ESP32Servo.h>

const int   PIN_PAN       = 15;
const int   PIN_TILT      = 2;
const int   BAUD_RATE     = 115200;
const float SMOOTH_FACTOR = 1.0f;

Servo  panServo, tiltServo;
float  currentPan  = 90.0f;
float  currentTilt = 90.0f;
int    targetPan   = 90;
int    targetTilt  = 90;
String inputBuffer = "";


void setup() {
  Serial.begin(BAUD_RATE);

  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  panServo.setPeriodHertz(50);
  tiltServo.setPeriodHertz(50);
  panServo.attach(PIN_PAN,   500, 2400);
  tiltServo.attach(PIN_TILT, 500, 2400);
  panServo.write(90);
  tiltServo.write(90);

  Serial.println("Turret ready — pan:GPIO15  tilt:GPIO2");
}


void loop() {
  readSerial();
  smoothMove();
  delay(10);
}


void readSerial() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') {
      parsePacket(inputBuffer);
      inputBuffer = "";
    } else if (c != '\r') {
      inputBuffer += c;
      if (inputBuffer.length() > 32) inputBuffer = "";
    }
  }
}

void parsePacket(String &line) {
  int comma = line.indexOf(',');
  if (comma < 0) return;
  targetPan  = constrain(line.substring(0, comma).toInt(), 0, 180);
  targetTilt = constrain(line.substring(comma + 1).toInt(), 0, 180);
}

void smoothMove() {
  currentPan  += (targetPan  - currentPan)  * SMOOTH_FACTOR;
  currentTilt += (targetTilt - currentTilt) * SMOOTH_FACTOR;
  panServo.write((int)currentPan);
  tiltServo.write((int)currentTilt);
}
