// CHEST node (CMP-004 #2): arc reactor ring, accent strip, boot rings, BME688 x2, shoulder pods.
// Shoulder pods are decorative covers that flip up (no launchers, nothing inside). They stall-stop
// and stow on any SAFE condition.
#if defined(ROLE_CHEST)
#include <Adafruit_BME680.h>
#include <Wire.h>
#include "calib.h"
#include "leds.h"
#include "node_common.h"
#include "pins.h"
#include "stservo.h"

using namespace proto;
const uint8_t node::SELF = CHEST;

// ---- pods: end positions stored in NVS from the serial console (include/calib.h, step S37)
static const uint8_t POD_L = 3, POD_R = 4;
static Calib cal("pods", POD_L, POD_R);      // "closed" = stowed down, "open" = up
static LineReader console;
// The pods need only ~2 % of stall torque to lift (docs/ENGINEERING_CALCS.md section 3, which reads these
// two values from this file). 12 % keeps a >5x margin and halves the pinch force near the pivot;
// the stall threshold must stay below the torque limit or load-based stall detection can never fire.
static const uint16_t POD_TORQUE_PERMILLE = 120;
static const int POD_STALL_PERMILLE = 80;
static sts::Bus servos(Serial1);
static uint8_t podState = 0;          // 0 down, 1 up, 2 moving, 3 stalled
static uint8_t podTarget = 0;         // 0 down, 1 up
static int podLoad = 0;
static uint32_t podMoveStart = 0, stallSince = 0, lastTick = 0, nextEnv = 0;

static Zone reactor(24, PIN_REACTOR, 150, 220, 255);
static Zone accent(30, PIN_ACCENT, 150, 220, 255);
static Zone boots(24, PIN_BOOTS, 255, 160, 60);
static Adafruit_BME680 bmeExt(&Wire), bmeInt(&Wire);
static bool extOk = false, intOk = false;
static float tExt = 0, rhExt = 0, pHpa = 0, tInt = 0, rhInt = 0;

static void podsGo(uint8_t up) {
  if (!cal.valid()) { podState = 3; return; }   // uncalibrated: never move
  podTarget = up;
  podMoveStart = millis();
  podState = 2;
  for (uint8_t id : {POD_L, POD_R}) {
    servos.torqueLimit(id, POD_TORQUE_PERMILLE);
    servos.torque(id, true);
  }
  servos.moveTo(POD_L, up ? cal.openA : cal.closedA, 800, 20);
  servos.moveTo(POD_R, up ? cal.openB : cal.closedB, 800, 20);
}
static void podsStop() {
  for (uint8_t id : {POD_L, POD_R}) {
    int p = servos.position(id);
    if (p >= 0) servos.moveTo(id, p, 800, 20);
  }
  podState = 3;
}

static void podTick() {
  if (podState != 2) return;
  int pl = servos.position(POD_L);
  podLoad = max(servos.load(POD_L), servos.load(POD_R));
  if (pl < 0) { podState = 3; node::flags |= 0x02; return; }   // bus dead: E-stop
  node::flags &= ~0x02;
  int goal = podTarget ? cal.openA : cal.closedA;
  if (abs(pl - goal) < 20) { podState = podTarget; return; }
  if (podLoad > POD_STALL_PERMILLE) {
    if (!stallSince) stallSince = millis();
    if (millis() - stallSince > 150) { podsStop(); node::event(E_POD_STALLED); stallSince = 0; }
  } else stallSince = 0;
  if (millis() - podMoveStart > 3000) { podsStop(); node::event(E_POD_STALLED, 1); }
}

static void envPoll() {
  if (millis() < nextEnv) return;
  nextEnv = millis() + 2000;
  if (extOk && bmeExt.performReading()) { tExt = bmeExt.temperature; rhExt = bmeExt.humidity; pHpa = bmeExt.pressure / 100.0f; }
  if (intOk && bmeInt.performReading()) { tInt = bmeInt.temperature; rhInt = bmeInt.humidity; }
  node::flags = (node::flags & ~0x01) | ((extOk && intOk) ? 0 : 0x01);
}

void roleSetup() {
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  extOk = bmeExt.begin(0x77);
  intOk = bmeInt.begin(0x76);
  for (Adafruit_BME680* b : {&bmeExt, &bmeInt}) {
    b->setTemperatureOversampling(BME680_OS_2X);
    b->setHumidityOversampling(BME680_OS_2X);
    b->setPressureOversampling(BME680_OS_2X);
    b->setGasHeater(0, 0);       // gas heater off: we only need T/RH/P, and it self-heats the sensor
  }
  if (!extOk || !intOk) node::event(E_SENSOR_FAIL, extOk ? 2 : 1);
  servos.begin(PIN_SERVO_RX, PIN_SERVO_TX);
  cal.load();
  reactor.begin(); accent.begin(); boots.begin();
  reactor.set(M_BOOT, 200); accent.set(M_IDLE, 60); boots.set(M_IDLE, 40);
  podsGo(0);                     // power-up: stow
}

void roleLoop() {
  uint32_t now = millis();
  if (now - lastTick >= 20) {
    lastTick = now;
    podTick();
    reactor.render(); accent.render(); boots.render();
  }
  envPoll();
  String line;
  if (console.poll(line) && !cal.console(servos, line)) Serial.println("commands: cal show|cal open|cal closed|cal reset|torque on|torque off");     // performReading() blocks ~ tens of ms with the heater off (estimate); OK at 0.5 Hz
}

void roleCommand(uint8_t seq, const uint8_t* d, uint8_t len) {
  switch (d[0]) {
    case C_PODS:
      if (len < 2) { node::ack(seq, false, A_BADARG); break; }
      if (!cal.valid()) { node::ack(seq, false, A_UNSAFE); break; }
      if (d[1] == P_UP) { if (node::busSilent) { node::ack(seq, false, A_UNSAFE); break; } podsGo(1); }
      else if (d[1] == P_DOWN) podsGo(0);
      else podsStop();
      node::ack(seq, true);
      break;
    case C_LED: {
      if (len < 3 || d[1] > M_SOLID) { node::ack(seq, false, A_BADARG); break; }
      uint8_t zone = len > 3 ? d[3] : 0;      // 0 all, 1 reactor, 2 accent, 3 boots
      if (zone == 0 || zone == 1) reactor.set(LedMode(d[1]), d[2]);
      if (zone == 0 || zone == 2) accent.set(LedMode(d[1]), d[2]);
      if (zone == 0 || zone == 3) boots.set(LedMode(d[1]), d[2]);
      node::ack(seq, true);
      break;
    }
    default: node::ack(seq, false, A_UNKNOWN);
  }
}

void roleSafe(Why) {
  podsGo(0);
  reactor.set(M_IDLE, 60); accent.set(M_IDLE, 30); boots.set(M_OFF, 0);
}

void roleTelemetry() {
  uint8_t d[8];
  put16(d, uint16_t(int16_t(tExt * 100)));
  d[2] = uint8_t(rhExt);
  put16(d + 3, uint16_t(pHpa));
  put16(d + 5, uint16_t(int16_t(tInt * 100)));
  d[7] = uint8_t(rhInt);
  canbus::send(T_TEL1, node::SELF, d, 8);
  d[0] = podState; d[1] = uint8_t(min(255, podLoad / 10)); d[2] = node::flags;
  canbus::send(T_TEL2, node::SELF, d, 3);
}

void setup() { nodeSetupCommon(); roleSetup(); }
void loop() { nodeLoopCommon(); }
#endif
