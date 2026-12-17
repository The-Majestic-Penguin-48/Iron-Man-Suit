// Shared node runtime: CAN receive loop, hub-heartbeat watchdog, ack/event helpers.
// Each role (helmet.cpp, chest.cpp, arm.cpp) implements the four hooks declared at the bottom.
#pragma once
#include <Arduino.h>
#include "canbus.h"
#include "protocol.h"

namespace node {

extern const uint8_t SELF;           // this node's proto::Node id
inline uint32_t lastHubHb = 0;
inline bool busSilent = true;        // true until the first hub heartbeat
inline uint32_t nextHb = 0, nextTel = 0;
inline uint8_t flags = 0;

inline void ack(uint8_t seq, bool ok, proto::AckErr err = proto::A_OK) {
  uint8_t d[3] = {seq, uint8_t(ok), uint8_t(err)};
  canbus::send(proto::T_ACK, SELF, d, 3);
}
inline void event(proto::Evt e, uint8_t a = 0, uint8_t b = 0) {
  uint8_t d[3] = {uint8_t(e), a, b};
  canbus::send(proto::T_EVT, SELF, d, 3);
}

}  // namespace node

// ---- hooks each role implements
void roleSetup();
void roleLoop();                                  // called every pass of loop(), keep it < 5 ms
void roleCommand(uint8_t seq, const uint8_t* d, uint8_t len);  // d[0] = Cmd
void roleSafe(proto::Why why);                    // hub SAFE frame or bus silence: go safe NOW
void roleTelemetry();                             // send T_TEL frames

inline void nodeSetupCommon() {
  Serial.begin(115200);
  canbus::begin();
  node::event(proto::E_BOOT);
}

inline void nodeLoopCommon() {
  using namespace node;
  twai_message_t m;
  while (canbus::receive(m)) {
    uint16_t id = m.identifier;
    proto::Type t = proto::typeOf(id);
    uint8_t from = proto::nodeOf(id);
    if (t == proto::T_HB && from == proto::HUB) {
      lastHubHb = millis();
      if (busSilent) busSilent = false;
    } else if (t == proto::T_SAFE) {
      roleSafe(proto::Why(m.data_length_code ? m.data[0] : 0));
    } else if (t == proto::T_CMD && (from == SELF || from == proto::ALL) && m.data_length_code >= 2) {
      roleCommand(m.data[0], m.data + 1, m.data_length_code - 1);
    }
  }
  uint32_t now = millis();
  if (!busSilent && now - lastHubHb > proto::BUS_SILENT_MS) {
    busSilent = true;
    roleSafe(proto::W_BUS);
  }
  flags = (flags & ~0x04) | (busSilent ? 0x04 : 0);
  if (now >= nextHb) { nextHb = now + proto::HB_PERIOD_MS; canbus::heartbeat(SELF, flags); canbus::service(); }
  if (now >= nextTel) { nextTel = now + proto::TEL_PERIOD_MS; roleTelemetry(); }
  roleLoop();
}
