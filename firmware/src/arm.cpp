// ARM node (CMP-004 #3/#4; build with -DARM_SIDE_LEFT or -DARM_SIDE_RIGHT):
// palm ring, forearm accent, palm FSR, forearm IMU. Pressing the palm plays the light-only
// "repulsor" effect locally (no round trip) and reports a palm event.
#if defined(ROLE_ARM)
#include <Adafruit_BNO08x.h>
#include <Wire.h>
#include "leds.h"
#include "node_common.h"
#include "pins.h"

using namespace proto;
#if defined(ARM_SIDE_LEFT)
const uint8_t node::SELF = ARM_L;
#else
const uint8_t node::SELF = ARM_R;
#endif

static const int FSR_PRESS = 2200, FSR_RELEASE = 1500;   // ADC counts (12-bit); tune in S37
static Zone palm(16, PIN_PALM, 170, 230, 255);
static Zone accent(10, PIN_ACCENT, 150, 220, 255);
static Adafruit_BNO08x imu(-1);
static sh2_SensorValue_t v;
static bool imuOk = false, pressed = false;
static uint16_t fsr = 0;
static int16_t ypr[3];
static uint32_t lastTick = 0, lastPalm = 0;
static float accMag = 9.8f;
static uint32_t lowGSince = 0;

void roleSetup() {
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  imuOk = imu.begin_I2C(0x4A, &Wire);
  if (imuOk) {
    imu.enableReport(SH2_GAME_ROTATION_VECTOR, 20000);
    imu.enableReport(SH2_ACCELEROMETER, 20000);
  } else {
    node::event(E_SENSOR_FAIL, 1);
  }
  analogReadResolution(12);
  palm.begin(); accent.begin();
  palm.set(M_BOOT, 120); accent.set(M_IDLE, 60);
}

void roleLoop() {
  uint32_t now = millis();
  if (now - lastTick >= 20) {
    lastTick = now;
    fsr = analogRead(PIN_FSR);
    if (!pressed && fsr > FSR_PRESS && now - lastPalm > 1600) {
      pressed = true;
      lastPalm = now;
      palm.set(M_REPULSOR, 255);
      node::event(E_PALM);
    } else if (pressed && fsr < FSR_RELEASE) {
      pressed = false;
    }
    palm.render(); accent.render();
  }
  while (imuOk && imu.getSensorEvent(&v)) {
    if (v.sensorId == SH2_GAME_ROTATION_VECTOR) {
      float r = v.un.gameRotationVector.real, i = v.un.gameRotationVector.i;
      float j = v.un.gameRotationVector.j, k = v.un.gameRotationVector.k;
      ypr[0] = int16_t(atan2f(2 * (i * j + k * r), i * i - j * j - k * k + r * r) * 572.96f);
      ypr[1] = int16_t(asinf(constrain(-2 * (i * k - j * r), -1.f, 1.f)) * 572.96f);
      ypr[2] = int16_t(atan2f(2 * (j * k + i * r), -i * i - j * j + k * k + r * r) * 572.96f);
    } else if (v.sensorId == SH2_ACCELEROMETER) {
      float x = v.un.accelerometer.x, y = v.un.accelerometer.y, z = v.un.accelerometer.z;
      accMag = sqrtf(x * x + y * y + z * z);
      // crude fall hint: > 300 ms of near free-fall. JARVIS only asks "are you all right?"
      if (accMag < 3.0f) { if (!lowGSince) lowGSince = now; if (now - lowGSince > 300) { node::event(E_FALL); lowGSince = now + 5000; } }
      else if (now > lowGSince) lowGSince = 0;
    }
  }
}

void roleCommand(uint8_t seq, const uint8_t* d, uint8_t len) {
  if (d[0] == C_LED) {
    if (len < 3 || d[1] > M_SOLID) { node::ack(seq, false, A_BADARG); return; }
    uint8_t zone = len > 3 ? d[3] : 0;    // 0 all, 1 palm, 2 accent
    if (zone == 0 || zone == 1) palm.set(LedMode(d[1]), d[2]);
    if ((zone == 0 || zone == 2) && d[1] != M_REPULSOR) accent.set(LedMode(d[1]), d[2]);
    node::ack(seq, true);
    return;
  }
  node::ack(seq, false, A_UNKNOWN);
}

void roleSafe(Why) { palm.set(M_IDLE, 40); accent.set(M_IDLE, 30); }

void roleTelemetry() {
  uint8_t d[8];
  put16(d, fsr);
  for (int i = 0; i < 3; i++) put16(d + 2 + 2 * i, uint16_t(ypr[i]));
  canbus::send(T_TEL1, node::SELF, d, 8);
}

void setup() { nodeSetupCommon(); roleSetup(); }
void loop() { nodeLoopCommon(); }
#endif
