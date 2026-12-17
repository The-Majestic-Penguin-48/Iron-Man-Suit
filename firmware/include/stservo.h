// Minimal Feetech STS-series (STS3215) serial bus servo driver.
// Packet: FF FF ID LEN INSTR PARAMS... CHK, CHK = ~(ID+LEN+INSTR+PARAMS) & 0xFF.
// Register addresses follow Feetech's SMS/STS memory table as used in the SCServo library
// (SMS_STS.h). VERIFY against the table for your servo firmware during manual step S34
// (read back position and load with the servo on the bench before trusting this file).
#pragma once
#include <Arduino.h>

namespace sts {

enum Reg : uint8_t {
  TORQUE_ENABLE = 40, ACC = 41, GOAL_POSITION = 42, GOAL_TIME = 44, GOAL_SPEED = 46,
  TORQUE_LIMIT = 48, LOCK = 55, PRESENT_POSITION = 56, PRESENT_SPEED = 58, PRESENT_LOAD = 60,
  PRESENT_VOLTAGE = 62, PRESENT_TEMPERATURE = 63, MOVING = 66,
};
enum Instr : uint8_t { PING = 0x01, READ = 0x02, WRITE = 0x03 };

// Set to 1 if your adapter echoes transmitted bytes back on RX (check in S34 with a logic analyser
// or by printing raw RX after a PING). The Waveshare Bus Servo Adapter (A) is expected not to echo.
#ifndef STS_ECHO
#define STS_ECHO 0
#endif

class Bus {
 public:
  explicit Bus(HardwareSerial& s) : ser_(s) {}

  void begin(int rx, int tx, uint32_t baud = 1000000) { ser_.begin(baud, SERIAL_8N1, rx, tx); ser_.setTimeout(4); }

  bool ping(uint8_t id) { return request(id, PING, nullptr, 0, nullptr, 0); }

  bool write8(uint8_t id, uint8_t reg, uint8_t v) { uint8_t p[2] = {reg, v}; return send(id, WRITE, p, 2); }
  bool write16(uint8_t id, uint8_t reg, uint16_t v) { uint8_t p[3] = {reg, uint8_t(v & 0xFF), uint8_t(v >> 8)}; return send(id, WRITE, p, 3); }

  // Position 0..4095 (360 deg), speed in steps/s, acc 0..254 (x100 steps/s^2)
  bool moveTo(uint8_t id, uint16_t pos, uint16_t speed, uint8_t acc) {
    uint8_t p[8] = {ACC, acc, uint8_t(pos & 0xFF), uint8_t(pos >> 8), 0, 0, uint8_t(speed & 0xFF), uint8_t(speed >> 8)};
    return send(id, WRITE, p, 8);
  }
  bool torque(uint8_t id, bool on) { return write8(id, TORQUE_ENABLE, on ? 1 : 0); }
  // limit in 0.1 % of max torque (1000 = 100 %). RAM register: re-apply after every power-up.
  bool torqueLimit(uint8_t id, uint16_t permille) { return write16(id, TORQUE_LIMIT, permille); }

  // returns -1 on failure
  int position(uint8_t id) {
    int v = read16(id, PRESENT_POSITION);
    if (v < 0) return -1;
    return (v & 0x8000) ? -(v & 0x7FFF) : v;
  }
  // Load magnitude in 0.1 % (bit 10 = direction). -1 on failure.
  int load(uint8_t id) {
    int v = read16(id, PRESENT_LOAD);
    return v < 0 ? -1 : (v & 0x3FF);
  }

 private:
  HardwareSerial& ser_;

  bool send(uint8_t id, uint8_t instr, const uint8_t* p, uint8_t n) {
    uint8_t buf[16];
    uint8_t len = n + 2, chk = id + len + instr;
    buf[0] = 0xFF; buf[1] = 0xFF; buf[2] = id; buf[3] = len; buf[4] = instr;
    for (uint8_t i = 0; i < n; i++) { buf[5 + i] = p[i]; chk += p[i]; }
    buf[5 + n] = ~chk;
    while (ser_.available()) ser_.read();
    ser_.write(buf, 6 + n);
    ser_.flush();
#if STS_ECHO
    uint8_t junk[16];
    ser_.readBytes(junk, 6 + n);
#endif
    return true;
  }

  bool request(uint8_t id, uint8_t instr, const uint8_t* p, uint8_t n, uint8_t* out, uint8_t outN) {
    send(id, instr, p, n);
    uint8_t h[5];
    // find header FF FF
    uint32_t t0 = millis();
    int ff = 0;
    while (ff < 2) {
      if (millis() - t0 > 4) return false;
      int c = ser_.read();
      if (c < 0) continue;
      ff = (c == 0xFF) ? ff + 1 : 0;
    }
    if (ser_.readBytes(h, 3) != 3) return false;           // id, len, error
    if (h[0] != id || h[1] != outN + 2) return false;
    uint8_t chk = h[0] + h[1] + h[2];
    for (uint8_t i = 0; i < outN; i++) {
      int c = -1;
      uint32_t t1 = millis();
      while (c < 0 && millis() - t1 < 4) c = ser_.read();
      if (c < 0) return false;
      out[i] = c;
      chk += c;
    }
    int c = -1;
    uint32_t t2 = millis();
    while (c < 0 && millis() - t2 < 4) c = ser_.read();
    return c >= 0 && uint8_t(~chk) == uint8_t(c);
  }

  int read16(uint8_t id, uint8_t reg) {
    uint8_t p[2] = {reg, 2}, out[2];
    if (!request(id, READ, p, 2, out, 2)) return -1;
    return out[0] | (out[1] << 8);
  }
};

}  // namespace sts
