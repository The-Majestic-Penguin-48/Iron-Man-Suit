// HUB (CMP-003): bridge between the Jetson (USB CDC, JSON lines) and the body CAN bus, plus the
// back-module sensors: three INA260 rail monitors, the rear ToF sensor, E-stop sense and back fans.
//
// Watchdogs:
//   * Jetson silent > 1 s  -> broadcast SAFE(host_lost) once a second until it returns
//     (nodes: faceplate open, pods stowed, lights dim)
//   * E-stop pressed (or its sense wire broken) -> refuse light/move commands, report "estop"
//     (the E-stop itself cuts LED5 and S6 in hardware; this is only the software mirror)
#if defined(ROLE_HUB)
#include <Adafruit_INA260.h>
#include <Adafruit_VL53L1X.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include "canbus.h"
#include "pins.h"
#include "protocol.h"

using namespace proto;

static Adafruit_INA260 inaA15, inaB20, inaS6;
static bool inaOk[3];
static Adafruit_VL53L1X tof;
static bool tofOk = false;
static int16_t rearMm = 0;
static uint32_t lastHost = 0, nextHb = 0, nextTel = 0, nextSafe = 0, lastRpm = 0;
static bool hostLost = true, estop = false, estopPrev = false;
static volatile uint32_t bfTach[2];
static uint16_t bfRpm[2];
static void IRAM_ATTR bt0() { bfTach[0]++; }
static void IRAM_ATTR bt1() { bfTach[1]++; }

// seq (CAN, 8-bit) -> Jetson command id
static uint32_t seqToId[256];
static uint8_t nextSeq = 1;

static char line[512];
static size_t lineLen = 0;

static void emit(JsonDocument& doc) {
  serializeJson(doc, Serial);
  Serial.write('\n');
}

static int nodeIndex(const char* n) {
  if (!n) return -1;
  if (!strcmp(n, "ALL")) return ALL;
  for (int i = 0; i < NODE_COUNT; i++) if (!strcmp(n, NODE_NAMES[i])) return i;
  return -1;
}
static int modeIndex(const char* m) {
  if (!m) return -1;
  for (int i = 0; i <= M_SOLID; i++) if (!strcmp(m, LED_MODE_NAMES[i])) return i;
  return -1;
}

static void ackJson(uint32_t id, bool ok, const char* err) {
  JsonDocument d;
  d["t"] = "ack"; d["id"] = id; d["ok"] = ok ? 1 : 0;
  if (!ok && err && *err) d["err"] = err;
  emit(d);
}

static void broadcastSafe(Why why) {
  uint8_t d[1] = {why};
  canbus::send(T_SAFE, ALL, d, 1);
}

static void handleCommand(JsonDocument& in) {
  uint32_t id = in["id"] | 0;
  const char* cmd = in["cmd"];
  int node = nodeIndex(in["node"]);
  if (!cmd || node < 0 || node == HUB) { ackJson(id, false, "bad_target"); return; }
  uint8_t d[8] = {0};
  uint8_t n = 2;
  uint8_t seq = nextSeq++;
  if (nextSeq == 0) nextSeq = 1;
  d[0] = seq;
  bool movingOrLight = true;
  if (!strcmp(cmd, "face")) {
    const char* a = in["arg"];
    d[1] = C_FACE;
    if (a && !strcmp(a, "open")) { d[2] = F_OPEN; movingOrLight = false; }
    else if (a && !strcmp(a, "stop")) { d[2] = F_STOP; movingOrLight = false; }
    else if (a && !strcmp(a, "close")) d[2] = F_CLOSE;
    else { ackJson(id, false, "bad_arg"); return; }
    n = 3;
  } else if (!strcmp(cmd, "pods")) {
    const char* a = in["arg"];
    d[1] = C_PODS;
    if (a && !strcmp(a, "up")) d[2] = P_UP;
    else if (a && !strcmp(a, "down")) { d[2] = P_DOWN; movingOrLight = false; }
    else if (a && !strcmp(a, "stop")) { d[2] = P_STOP; movingOrLight = false; }
    else { ackJson(id, false, "bad_arg"); return; }
    n = 3;
  } else if (!strcmp(cmd, "fan")) {
    float lv = in["arg"] | 0.6f;
    d[1] = C_FAN;
    d[2] = uint8_t(constrain(lv, 0.3f, 1.0f) * 100);
    n = 3;
    movingOrLight = false;          // ventilation is always allowed
  } else if (!strcmp(cmd, "led") || !strcmp(cmd, "eyes")) {
    int m = modeIndex(in["arg"]["mode"] | "idle");
    float lv = in["arg"]["level"] | 0.35f;
    if (m < 0) { ackJson(id, false, "bad_arg"); return; }
    d[1] = !strcmp(cmd, "eyes") ? C_EYES : C_LED;
    d[2] = uint8_t(m);
    d[3] = uint8_t(constrain(lv, 0.0f, 1.0f) * 255);
    d[4] = in["arg"]["zone"] | 0;
    n = 5;
  } else {
    ackJson(id, false, "unknown_cmd");
    return;
  }
  if (estop && movingOrLight) { ackJson(id, false, "estop"); return; }
  seqToId[seq] = id;
  canbus::send(T_CMD, node, d, n);
  if (node == ALL) ackJson(id, true, "");   // broadcast: individual node acks are also relayed
}

static void readHost() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      line[lineLen] = 0;
      lastHost = millis();
      if (hostLost) { hostLost = false; }
      JsonDocument in;
      if (lineLen && deserializeJson(in, line, lineLen) == DeserializationError::Ok) {
        const char* t = in["t"];
        if (t && !strcmp(t, "cmd")) handleCommand(in);
      }
      lineLen = 0;
    } else if (lineLen < sizeof(line) - 1) {
      line[lineLen++] = c;
    } else {
      lineLen = 0;   // overlong line: drop
    }
  }
}

static int16_t s16(const uint8_t* p) { return int16_t(get16(p)); }

static void relayCan() {
  twai_message_t m;
  while (canbus::receive(m)) {
    Type t = typeOf(m.identifier);
    uint8_t node = nodeOf(m.identifier);
    if (node >= NODE_COUNT || node == HUB) continue;
    const uint8_t* d = m.data;
    JsonDocument o;
    o["node"] = NODE_NAMES[node];
    switch (t) {
      case T_HB: o["t"] = "hb"; o["up"] = get32(d); o["flags"] = d[4]; break;
      case T_ACK: {
        o.clear();
        ackJson(seqToId[d[0]], d[1], d[2] < 7 ? ACK_ERR_NAMES[d[2]] : "error");
        continue;
      }
      case T_EVT:
        o["t"] = "evt";
        o["evt"] = d[0] < 10 ? EVT_NAMES[d[0]] : "unknown";
        if (d[0] == E_AUTO_OPEN && d[1] < 7) o["why"] = WHY_NAMES[d[1]];
        else o["a"] = d[1];
        break;
      case T_TEL1: case T_TEL2: case T_TEL3:
        o["t"] = "tel";
        if (node == HELMET && t == T_TEL1) {
          o["co2"] = get16(d); o["face"] = FACE_NAMES[d[2] < 7 ? d[2] : 0]; o["face_pos"] = d[3];
          o["face_load"] = d[4]; o["btn_close"] = d[5]; o["flags"] = d[6];
          if (d[7]) o["why_last_open"] = WHY_NAMES[d[7] < 7 ? d[7] : 0];
        } else if (node == HELMET && t == T_TEL2) {
          JsonArray f = o["fan"].to<JsonArray>();
          for (int i = 0; i < 4; i++) f.add(get16(d + 2 * i));
        } else if (node == HELMET && t == T_TEL3) {
          o["thermal_max"] = s16(d) / 10.0;
          o["yaw"] = s16(d + 2) / 10.0; o["pitch"] = s16(d + 4) / 10.0; o["roll"] = s16(d + 6) / 10.0;
        } else if (node == CHEST && t == T_TEL1) {
          o["t_ext"] = s16(d) / 100.0; o["rh_ext"] = d[2]; o["p_hpa"] = get16(d + 3);
          o["t_int"] = s16(d + 5) / 100.0; o["rh_int"] = d[7];
        } else if (node == CHEST && t == T_TEL2) {
          static const char* const P[] = {"down", "up", "moving", "stalled"};
          o["pods"] = P[d[0] & 3]; o["pod_load"] = d[1]; o["flags"] = d[2];
        } else if ((node == ARM_L || node == ARM_R) && t == T_TEL1) {
          o["fsr"] = get16(d);
          o["yaw"] = s16(d + 2) / 10.0; o["pitch"] = s16(d + 4) / 10.0; o["roll"] = s16(d + 6) / 10.0;
        }
        break;
      default: continue;
    }
    emit(o);
  }
}

static void hubTelemetry() {
  JsonDocument o;
  o["t"] = "tel"; o["node"] = "HUB";
  JsonObject r = o["rails"].to<JsonObject>();
  Adafruit_INA260* ina[3] = {&inaA15, &inaB20, &inaS6};
  const char* names[3] = {"A15", "B20", "S6"};
  for (int i = 0; i < 3; i++) {
    if (!inaOk[i]) continue;
    JsonObject x = r[names[i]].to<JsonObject>();
    x["v"] = round(ina[i]->readBusVoltage()) / 1000.0;
    x["a"] = round(ina[i]->readCurrent()) / 1000.0;
  }
  o["estop"] = estop ? 1 : 0;
  if (tofOk) o["rear_mm"] = rearMm;
  JsonArray f = o["back_fan"].to<JsonArray>();
  f.add(bfRpm[0]); f.add(bfRpm[1]);
  emit(o);
  JsonDocument hb;
  hb["t"] = "hb"; hb["node"] = "HUB"; hb["up"] = millis();
  emit(hb);
}

void setup() {
  Serial.begin(921600);          // native USB CDC: the baud value is ignored
  pinMode(PIN_ESTOP_SENSE, INPUT_PULLUP);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  inaOk[0] = inaA15.begin(0x40, &Wire);
  inaOk[1] = inaB20.begin(0x41, &Wire);
  inaOk[2] = inaS6.begin(0x44, &Wire);
  tofOk = tof.begin(0x29, &Wire);
  if (tofOk) { tof.setTimingBudget(50); tof.startRanging(); }
  for (int i = 0; i < 2; i++) { ledcSetup(i, 25000, 8); ledcWrite(i, 160); }
  ledcAttachPin(PIN_BACKFAN_PWM_A, 0);
  ledcAttachPin(PIN_BACKFAN_PWM_B, 1);
  pinMode(PIN_BACKFAN_TACH_A, INPUT_PULLUP);
  pinMode(PIN_BACKFAN_TACH_B, INPUT_PULLUP);
  attachInterrupt(PIN_BACKFAN_TACH_A, bt0, FALLING);
  attachInterrupt(PIN_BACKFAN_TACH_B, bt1, FALLING);
  canbus::begin();
}

void loop() {
  uint32_t now = millis();
  readHost();
  relayCan();
  estop = digitalRead(PIN_ESTOP_SENSE) == HIGH;    // pressed or broken wire
  if (estop && !estopPrev) {
    JsonDocument e; e["t"] = "evt"; e["node"] = "HUB"; e["evt"] = "estop"; emit(e);
    broadcastSafe(W_ESTOP);
  }
  estopPrev = estop;
  if (tofOk && tof.dataReady()) { rearMm = tof.distance(); tof.clearInterrupt(); }
  if (!hostLost && now - lastHost > HOST_TIMEOUT_MS) hostLost = true;
  if (hostLost && now >= nextSafe) { nextSafe = now + 1000; broadcastSafe(W_HOST); }
  if (now >= nextHb) { nextHb = now + HB_PERIOD_MS; canbus::heartbeat(HUB, (estop ? 1 : 0) | (hostLost ? 2 : 0)); canbus::service(); }
  if (now >= nextTel) { nextTel = now + TEL_PERIOD_MS; hubTelemetry(); }
  if (now - lastRpm >= 1000) {
    uint32_t dt = now - lastRpm; lastRpm = now;
    for (int i = 0; i < 2; i++) { noInterrupts(); uint32_t c = bfTach[i]; bfTach[i] = 0; interrupts(); bfRpm[i] = c * 30000 / dt; }
  }
}
#endif
