// Servo calibration stored in NVS (survives reflashing), set from a serial console on the node's
// USB port during manual steps S35 (faceplate) and S37 (pods):
//
//   cal show           print stored positions and live servo readings
//   torque off         servos limp so the mechanism can be moved by hand
//   cal closed         store the current positions as CLOSED (faceplate) / DOWN (pods)
//   cal open           store the current positions as OPEN / UP
//   torque on          servos hold again
//   cal reset          forget calibration (node then refuses to move until calibrated)
//
// Until both ends are stored the node keeps its servos limp and reports a sensor fault flag.
#pragma once
#include <Arduino.h>
#include <Preferences.h>
#include "stservo.h"

struct Calib {
  const char* ns;
  uint8_t idA, idB;
  int closedA = -1, closedB = -1, openA = -1, openB = -1;

  Calib(const char* ns_, uint8_t a, uint8_t b) : ns(ns_), idA(a), idB(b) {}

  bool valid() const {
    return closedA >= 0 && closedB >= 0 && openA >= 0 && openB >= 0 && abs(openA - closedA) > 200 && abs(openB - closedB) > 200;
  }

  void load() {
    Preferences p;
    p.begin(ns, true);
    closedA = p.getInt("cA", -1); closedB = p.getInt("cB", -1);
    openA = p.getInt("oA", -1); openB = p.getInt("oB", -1);
    p.end();
  }

  void save() {
    Preferences p;
    p.begin(ns, false);
    p.putInt("cA", closedA); p.putInt("cB", closedB); p.putInt("oA", openA); p.putInt("oB", openB);
    p.end();
  }

  // fraction 0..span (0 = closed/down) -> raw servo positions
  int rawA(int v, int span) const { return closedA + (openA - closedA) * v / span; }
  int rawB(int v, int span) const { return closedB + (openB - closedB) * v / span; }
  int fromRawA(int raw, int span) const { return (raw - closedA) * span / (openA - closedA); }

  // returns true if a line was handled
  bool console(sts::Bus& bus, String line) {
    line.trim();
    if (line == "cal show") {
      Serial.printf("[%s] closed A=%d B=%d  open A=%d B=%d  valid=%d\n", ns, closedA, closedB, openA, openB, valid());
      Serial.printf("live A=%d B=%d  loadA=%d loadB=%d\n", bus.position(idA), bus.position(idB), bus.load(idA), bus.load(idB));
    } else if (line == "torque off") {
      bus.torque(idA, false); bus.torque(idB, false); Serial.println("servos limp");
    } else if (line == "torque on") {
      bus.torque(idA, true); bus.torque(idB, true); Serial.println("servos holding");
    } else if (line == "cal closed" || line == "cal open") {
      int a = bus.position(idA), b = bus.position(idB);
      if (a < 0 || b < 0) { Serial.println("servo not answering"); return true; }
      if (line == "cal closed") { closedA = a; closedB = b; } else { openA = a; openB = b; }
      save();
      Serial.printf("stored %s A=%d B=%d\n", line.c_str() + 4, a, b);
    } else if (line == "cal reset") {
      closedA = closedB = openA = openB = -1; save(); Serial.println("calibration cleared");
    } else {
      return false;
    }
    return true;
  }
};

// Line reader for the USB serial console (non-blocking).
struct LineReader {
  String buf;
  bool poll(String& out) {
    while (Serial.available()) {
      char c = Serial.read();
      if (c == '\n' || c == '\r') {
        if (buf.length()) { out = buf; buf = ""; return true; }
      } else if (buf.length() < 80) {
        buf += c;
      }
    }
    return false;
  }
};
