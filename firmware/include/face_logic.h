// Faceplate and breathing-safety logic for the HELMET node, free of hardware calls so it can be
// unit-tested on a PC (firmware/test/host/test_face_logic.cpp, run by CI with g++).
//
// Coordinates: facePos 0 = closed, OPEN_STEPS = fully open (75 deg of an STS3215: 853 of 4096 steps).
// The caller feeds sensor readings into tick() every 20 ms and writes the returned servo target.
#pragma once
#include <stdint.h>
#include <stdlib.h>
#include "protocol.h"

namespace face {

static const int OPEN_STEPS = 853;
static const int STEP_PER_TICK = 18;          // 20 ms tick -> ~62 deg/s
static const int STALL_LOAD_PERMILLE = 200;   // 80 % of the 25 % torque limit
static const uint32_t STALL_MS = 150;
static const uint32_t SERVO_DEAD_MS = 300;
static const uint32_t CO2_SILENT_MS = 15000;
static const uint32_t FAN_LOW_MS = 2000;
static const int MANUAL_MOVE_STEPS = 50;      // ~4 deg moved by hand while holding still

struct Inputs {
  uint32_t now = 0;
  int pos = -1;              // measured position (0..OPEN_STEPS), -1 = servo did not answer
  int load = 0;              // permille, max of both servos
  bool btn = false;          // HLM-005 held
  uint16_t co2 = 0;          // ppm, last good reading
  uint32_t lastCo2Ok = 0;    // millis of last good CO2 reading
  uint16_t fanRpm[4] = {0, 0, 0, 0};
  bool busSilent = false;
};

struct Output {
  int writePos = -1;         // >= 0: command servos to this position this tick
  bool fanFull = false;      // set fans to 100 %
  proto::Evt evt = proto::Evt(0);
  uint8_t evtArg = 0;
};

class Controller {
 public:
  proto::FaceState state = proto::FS_UNKNOWN;
  int pos = OPEN_STEPS;
  int target = OPEN_STEPS;
  bool servoAlive = false;
  bool closeArmed = false;
  bool co2Fault = false;
  uint8_t whyLastOpen = proto::W_NONE;

  // ---- commands
  void open(proto::Why why, Output* out = nullptr) {
    target = OPEN_STEPS;
    closeArmed = false;
    if (why != proto::W_NONE) {
      if (out && whyLastOpen != why && pos < OPEN_STEPS - 3) { out->evt = proto::E_AUTO_OPEN; out->evtArg = why; }
      whyLastOpen = why;
    }
  }
  void stop() { target = pos; closeArmed = false; }
  proto::AckErr close(const Inputs& in) {
    if (!servoAlive) return proto::A_ESTOP;
    if (!in.btn) return proto::A_BUTTON;
    if (in.busSilent || co2Fault || in.co2 >= proto::CO2_CLOSE_BLOCK_PPM) return proto::A_UNSAFE;
    closeArmed = true;
    target = 0;
    return proto::A_OK;
  }
  void safe(proto::Why why, Output* out = nullptr) { open(why, out); }

  // ---- every 20 ms
  Output tick(const Inputs& in) {
    Output out;
    // servo liveness / position
    if (in.pos >= 0) {
      if (!servoAlive) lastOk_ = in.now;
      servoAlive = true;
      lastOk_ = in.now;
      bool moving = state == proto::FS_OPENING || state == proto::FS_CLOSING;
      if (!moving && started_ && abs(in.pos - pos) > MANUAL_MOVE_STEPS) {
        out.evt = proto::E_FACE_MANUAL;
        target = in.pos;
      }
      started_ = true;
      pos = clamp(in.pos, 0, OPEN_STEPS);
    } else if (in.now - lastOk_ > SERVO_DEAD_MS) {
      servoAlive = false;
      state = proto::FS_LIMP;
      closeArmed = false;
      target = pos;
    }

    // breathing safety (works whatever the servo state; opening a limp faceplate is a no-op)
    co2Fault = in.now - in.lastCo2Ok > CO2_SILENT_MS;
    bool notOpen = pos < OPEN_STEPS - 8;
    if (in.co2 >= proto::CO2_OPEN_PPM) { open(proto::W_CO2, &out); out.fanFull = true; }
    if (notOpen && co2Fault) open(proto::W_SENSOR, &out);
    for (int i = 0; i < 4; i++) {
      if (in.fanRpm[i] < proto::FAN_MIN_RPM) {
        if (!fanLow_[i]) fanLow_[i] = in.now ? in.now : 1;
        if (notOpen && in.now - fanLow_[i] > FAN_LOW_MS) open(proto::W_FAN, &out);
      } else {
        fanLow_[i] = 0;
      }
    }
    if (in.busSilent && target < pos) open(proto::W_BUS, &out);
    if (!servoAlive) return out;

    // hold-to-run
    bool closing = target < pos;
    if (closing && (!in.btn || !closeArmed)) { target = pos; closeArmed = false; closing = false; }

    // stall -> reverse
    if (closing && in.load > STALL_LOAD_PERMILLE) {
      if (!stallSince_) stallSince_ = in.now ? in.now : 1;
      if (in.now - stallSince_ > STALL_MS) {
        stallSince_ = 0;
        open(proto::W_NONE);
        out.evt = proto::E_FACE_STALLED;
      }
    } else {
      stallSince_ = 0;
    }

    if (target != pos) {
      int step = clamp(target - pos, -STEP_PER_TICK, STEP_PER_TICK);
      out.writePos = pos + step;
      state = step > 0 ? proto::FS_OPENING : proto::FS_CLOSING;
    } else {
      state = pos >= OPEN_STEPS - 3 ? proto::FS_OPEN : pos <= 3 ? proto::FS_CLOSED : proto::FS_STOPPED;
    }
    return out;
  }

 private:
  uint32_t lastOk_ = 0, stallSince_ = 0, fanLow_[4] = {0, 0, 0, 0};
  bool started_ = false;
  static int clamp(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }
};

}  // namespace face
