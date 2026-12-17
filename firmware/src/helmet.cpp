// HELMET node (CMP-004 #1): faceplate servos, helmet fans, CO2, eye LEDs, IMU, thermal camera.
//
// This node is the last line of software defence for breathing. It acts on its own, without the
// Jetson or the hub, and the safe direction is always OPEN:
//   * CLOSE only while HLM-005 is held (hold-to-run) and only on a CLOSE command received while held
//   * stall (load above limit while closing) -> reverse to OPEN, event face_stalled
//   * CO2 >= 2500 ppm, a fan below 500 rpm while closed, CO2 sensor silent > 15 s while closed,
//     hub heartbeat missing > 500 ms, or a SAFE frame -> OPEN and fans to 100 %
//   * servo bus dead (E-stop cut S6) -> state LIMP; the magnetic detent (ACT-004) holds an open faceplate
#if defined(ROLE_HELMET)
#include <Adafruit_BNO08x.h>
#include <Adafruit_MLX90640.h>
#include <Wire.h>
#include "leds.h"
#include "node_common.h"
#include "pins.h"
#include "stservo.h"

using namespace proto;
const uint8_t node::SELF = HELMET;

// ---------------- faceplate calibration (set in manual step S35; values are placeholders)
static const uint8_t SERVO_L = 1, SERVO_R = 2;
static const int OPEN_POS_L = 2048 + 853, CLOSED_POS_L = 2048;   // 853 steps = 75 deg
static const int OPEN_POS_R = 2048 - 853, CLOSED_POS_R = 2048;   // right servo mirrored
static const uint16_t TORQUE_LIMIT_PERMILLE = 250;              // 25 % (ENGINEERING_CALCS sec. 3)
static const int STALL_LOAD_PERMILLE = 200;                      // 80 % of the limit
static const uint32_t STALL_MS = 150;
static const int STEP_PER_TICK = 18;                             // 20 ms tick -> ~62 deg/s
static const uint32_t SERVO_DEAD_MS = 300;

static sts::Bus servos(Serial1);
static int facePos = 853;            // 0 = closed, 853 = open (common coordinate)
static int faceTarget = 853;
static FaceState faceState = FS_UNKNOWN;
static bool servoAlive = false;
static uint32_t lastServoOk = 0, stallSince = 0, lastTick = 0;
static int lastLoad = 0;
static uint8_t whyLastOpen = W_NONE;
static bool closeArmed = false;

// ---------------- fans
static const int FAN_PWM[4] = {PIN_FAN_PWM_0, PIN_FAN_PWM_1, PIN_FAN_PWM_2, PIN_FAN_PWM_3};
static const int FAN_TACH[4] = {PIN_FAN_TACH_0, PIN_FAN_TACH_1, PIN_FAN_TACH_2, PIN_FAN_TACH_3};
static volatile uint32_t tachCount[4];
static uint16_t fanRpm[4];
static uint8_t fanDutyPct = 60;
static uint32_t lastRpmCalc = 0, fanLowSince[4];
static void IRAM_ATTR tach0() { tachCount[0]++; }
static void IRAM_ATTR tach1() { tachCount[1]++; }
static void IRAM_ATTR tach2() { tachCount[2]++; }
static void IRAM_ATTR tach3() { tachCount[3]++; }

// ---------------- CO2 (SCD41, driven directly over I2C: start 0x21B1, ready 0xE4B8, read 0xEC05)
static const uint8_t SCD41_ADDR = 0x62;
static uint16_t co2 = 0;
static uint32_t lastCo2Ok = 0, nextCo2Poll = 0;
static bool co2Fault = false;

static uint8_t sensirionCrc(const uint8_t* d) {
  uint8_t crc = 0xFF;
  for (int i = 0; i < 2; i++) {
    crc ^= d[i];
    for (int b = 0; b < 8; b++) crc = (crc & 0x80) ? (crc << 1) ^ 0x31 : crc << 1;
  }
  return crc;
}
static bool scdCmd(uint16_t cmd) {
  Wire.beginTransmission(SCD41_ADDR);
  Wire.write(cmd >> 8); Wire.write(cmd & 0xFF);
  return Wire.endTransmission() == 0;
}
static bool scdReadWords(uint16_t* w, int n) {
  uint8_t buf[9];
  if (Wire.requestFrom(SCD41_ADDR, uint8_t(3 * n)) != 3 * n) return false;
  for (int i = 0; i < 3 * n; i++) buf[i] = Wire.read();
  for (int i = 0; i < n; i++) {
    if (sensirionCrc(buf + 3 * i) != buf[3 * i + 2]) return false;
    w[i] = (buf[3 * i] << 8) | buf[3 * i + 1];
  }
  return true;
}
static void co2Poll() {          // non-blocking: ask "ready?", read when ready (every ~5 s)
  if (millis() < nextCo2Poll) return;
  nextCo2Poll = millis() + 1000;
  uint16_t st;
  if (!scdCmd(0xE4B8)) return;
  delay(1);
  if (!scdReadWords(&st, 1) || (st & 0x07FF) == 0) return;
  if (!scdCmd(0xEC05)) return;
  delay(1);
  uint16_t w[3];
  if (scdReadWords(w, 3) && w[0] > 0) { co2 = w[0]; lastCo2Ok = millis(); }
}

// ---------------- other peripherals
static Zone eyes(12, PIN_EYES, 200, 230, 255, NEO_GRBW + NEO_KHZ800);   // 2 x 6 px SK6812 RGBW (verify strip type)
static Adafruit_BNO08x imu(-1);
static sh2_SensorValue_t imuVal;
static int16_t ypr[3];
static bool imuOk = false;
static TwoWire wire2(1);
static Adafruit_MLX90640 mlx;
static volatile int16_t thermalMax10 = 0;
static bool btnHeld() { return digitalRead(PIN_CLOSE_BTN) == LOW; }

// ---------------- faceplate control
static void event(Evt e, uint8_t a = 0) { node::event(e, a); }
static void setFan(uint8_t pct) {
  fanDutyPct = max<uint8_t>(FAN_MIN_DUTY_PCT, min<uint8_t>(100, pct));
  for (int i = 0; i < 4; i++) ledcWrite(i, fanDutyPct * 255 / 100);
}
static void openFace(Why why) {
  faceTarget = 853;
  closeArmed = false;
  if (why != W_NONE && whyLastOpen != why && facePos < 850) event(E_AUTO_OPEN, why);
  if (why != W_NONE) whyLastOpen = why;
}

static void writeServos(int p) {
  int l = CLOSED_POS_L + (OPEN_POS_L - CLOSED_POS_L) * p / 853;
  int r = CLOSED_POS_R + (OPEN_POS_R - CLOSED_POS_R) * p / 853;
  servos.moveTo(SERVO_L, l, 1500, 30);
  servos.moveTo(SERVO_R, r, 1500, 30);
}

static void servoInit() {
  for (uint8_t id : {SERVO_L, SERVO_R}) {
    servos.torqueLimit(id, TORQUE_LIMIT_PERMILLE);
    servos.torque(id, true);
  }
}

static void faceTick() {
  // read actual position from the left servo (both are mechanically tied through the faceplate)
  int raw = servos.position(SERVO_L);
  int ld = servos.load(SERVO_L);
  int ld2 = servos.load(SERVO_R);
  uint32_t now = millis();
  if (raw >= 0) {
    if (!servoAlive) servoInit();              // power just came back (E-stop released): re-apply limits
    servoAlive = true;
    lastServoOk = now;
    int p = (raw - CLOSED_POS_L) * 853 / (OPEN_POS_L - CLOSED_POS_L);
    // moved by hand (manual release) while we were holding still?
    if (faceState != FS_OPENING && faceState != FS_CLOSING && abs(p - facePos) > 50) {
      event(E_FACE_MANUAL);
      faceTarget = p;
    }
    facePos = constrain(p, 0, 853);
    lastLoad = max(ld, ld2);
  } else if (now - lastServoOk > SERVO_DEAD_MS) {
    servoAlive = false;                       // S6 cut by E-stop or wiring fault
    faceState = FS_LIMP;
    node::flags |= 0x02;
    return;
  }
  node::flags &= ~0x02;

  bool closing = faceTarget < facePos;
  if (closing && (!btnHeld() || !closeArmed)) {     // hold-to-run: let go = stop where it is
    faceTarget = facePos;
    closeArmed = false;
    closing = false;
  }
  if (closing && lastLoad > STALL_LOAD_PERMILLE) {
    if (!stallSince) stallSince = now;
    if (now - stallSince > STALL_MS) {
      event(E_FACE_STALLED);
      stallSince = 0;
      openFace(W_NONE);
    }
  } else {
    stallSince = 0;
  }
  if (faceTarget != facePos) {
    int step = constrain(faceTarget - facePos, -STEP_PER_TICK, STEP_PER_TICK);
    writeServos(facePos + step);
    faceState = step > 0 ? FS_OPENING : FS_CLOSING;
  } else {
    faceState = facePos >= 850 ? FS_OPEN : facePos <= 3 ? FS_CLOSED : FS_STOPPED;
  }
}

// ---------------- autonomous safety
static void safetyTick() {
  uint32_t now = millis();
  bool closedish = facePos < 845;
  co2Fault = (now - lastCo2Ok > 15000);
  node::flags = (node::flags & ~0x01) | (co2Fault ? 0x01 : 0);
  if (co2 >= CO2_OPEN_PPM) { openFace(W_CO2); setFan(100); }
  if (closedish && co2Fault) openFace(W_SENSOR);
  for (int i = 0; i < 4; i++) {
    if (fanRpm[i] < FAN_MIN_RPM) {
      if (!fanLowSince[i]) fanLowSince[i] = now;
      if (closedish && now - fanLowSince[i] > 2000) openFace(W_FAN);
    } else {
      fanLowSince[i] = 0;
    }
  }
}

// ---------------- thermal camera on core 0 (getFrame blocks for hundreds of ms)
static void thermalTask(void*) {
  static float frame[32 * 24];
  for (;;) {
    if (mlx.getFrame(frame) == 0) {
      float mx = -40;
      for (float v : frame) mx = max(mx, v);
      thermalMax10 = int16_t(mx * 10);
    }
    vTaskDelay(pdMS_TO_TICKS(250));
  }
}

// ---------------- hooks
void roleSetup() {
  pinMode(PIN_CLOSE_BTN, INPUT_PULLUP);
  for (int i = 0; i < 4; i++) {
    ledcSetup(i, 25000, 8);
    ledcAttachPin(FAN_PWM[i], i);
    pinMode(FAN_TACH[i], INPUT_PULLUP);
  }
  attachInterrupt(FAN_TACH[0], tach0, FALLING);
  attachInterrupt(FAN_TACH[1], tach1, FALLING);
  attachInterrupt(FAN_TACH[2], tach2, FALLING);
  attachInterrupt(FAN_TACH[3], tach3, FALLING);
  setFan(60);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  scdCmd(0x3F86);                 // stop periodic measurement (in case it was running)
  delay(500);
  scdCmd(0x21B1);                 // start periodic measurement (5 s)
  lastCo2Ok = millis();           // allow the first reading to arrive
  imuOk = imu.begin_I2C(0x4A, &Wire) && imu.enableReport(SH2_GAME_ROTATION_VECTOR, 20000);
  wire2.begin(PIN_SDA2, PIN_SCL2, 400000);
  if (mlx.begin(MLX90640_I2CADDR_DEFAULT, &wire2)) {
    mlx.setMode(MLX90640_CHESS);
    mlx.setResolution(MLX90640_ADC_18BIT);
    mlx.setRefreshRate(MLX90640_4_HZ);
    xTaskCreatePinnedToCore(thermalTask, "thermal", 8192, nullptr, 1, nullptr, 0);
  } else {
    event(E_SENSOR_FAIL, 2);
  }
  servos.begin(PIN_SERVO_RX, PIN_SERVO_TX);
  servoInit();
  eyes.begin();
  eyes.set(M_BOOT, 180);
  faceTarget = 853;               // power-up: always go open
}

void roleLoop() {
  uint32_t now = millis();
  if (now - lastTick >= 20) {
    lastTick = now;
    faceTick();
    safetyTick();
    eyes.render();
  }
  if (now - lastRpmCalc >= 1000) {
    uint32_t dt = now - lastRpmCalc;
    lastRpmCalc = now;
    for (int i = 0; i < 4; i++) {
      noInterrupts();
      uint32_t c = tachCount[i];
      tachCount[i] = 0;
      interrupts();
      fanRpm[i] = c * 60000 / 2 / dt;   // 2 pulses per revolution
    }
  }
  co2Poll();
  if (imuOk && imu.getSensorEvent(&imuVal) && imuVal.sensorId == SH2_GAME_ROTATION_VECTOR) {
    float qr = imuVal.un.gameRotationVector.real, qi = imuVal.un.gameRotationVector.i;
    float qj = imuVal.un.gameRotationVector.j, qk = imuVal.un.gameRotationVector.k;
    ypr[0] = int16_t(atan2f(2 * (qi * qj + qk * qr), qi * qi - qj * qj - qk * qk + qr * qr) * 572.96f);
    ypr[1] = int16_t(asinf(constrain(-2 * (qi * qk - qj * qr), -1.f, 1.f)) * 572.96f);
    ypr[2] = int16_t(atan2f(2 * (qj * qk + qi * qr), -qi * qi - qj * qj + qk * qk + qr * qr) * 572.96f);
  }
}

void roleCommand(uint8_t seq, const uint8_t* d, uint8_t len) {
  switch (d[0]) {
    case C_FACE: {
      uint8_t a = len > 1 ? d[1] : 255;
      if (a == F_OPEN) { openFace(W_NONE); node::ack(seq, true); }
      else if (a == F_STOP) { faceTarget = facePos; node::ack(seq, true); }
      else if (a == F_CLOSE) {
        if (!servoAlive) node::ack(seq, false, A_ESTOP);
        else if (!btnHeld()) node::ack(seq, false, A_BUTTON);
        else if (node::busSilent || co2Fault || co2 >= CO2_CLOSE_BLOCK_PPM) node::ack(seq, false, A_UNSAFE);
        else { closeArmed = true; faceTarget = 0; node::ack(seq, true); }
      } else node::ack(seq, false, A_BADARG);
      break;
    }
    case C_FAN: setFan(len > 1 ? d[1] : 60); node::ack(seq, true); break;
    case C_EYES: case C_LED:
      if (len < 3 || d[1] > M_SOLID) { node::ack(seq, false, A_BADARG); break; }
      eyes.set(LedMode(d[1]), d[2]);
      node::ack(seq, true);
      break;
    default: node::ack(seq, false, A_UNKNOWN);
  }
}

void roleSafe(Why why) {
  openFace(why);
  setFan(100);
  eyes.set(M_IDLE, 60);
}

void roleTelemetry() {
  uint8_t d[8];
  put16(d, co2);
  d[2] = faceState;
  d[3] = uint8_t(facePos * 75 / 853);
  d[4] = uint8_t(min(255, lastLoad / 10));
  d[5] = btnHeld();
  d[6] = node::flags;
  d[7] = whyLastOpen;
  canbus::send(T_TEL1, node::SELF, d, 8);
  for (int i = 0; i < 4; i++) put16(d + 2 * i, fanRpm[i]);
  canbus::send(T_TEL2, node::SELF, d, 8);
  put16(d, uint16_t(thermalMax10));
  for (int i = 0; i < 3; i++) put16(d + 2 + 2 * i, uint16_t(ypr[i]));
  canbus::send(T_TEL3, node::SELF, d, 8);
}

void setup() { nodeSetupCommon(); roleSetup(); }
void loop() { nodeLoopCommon(); }
#endif
