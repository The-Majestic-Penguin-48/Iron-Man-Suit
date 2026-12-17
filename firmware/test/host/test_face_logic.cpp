// Host unit tests for include/face_logic.h.  Build and run:
//   g++ -std=c++17 -Wall -I firmware/include firmware/test/host/test_face_logic.cpp -o /tmp/t && /tmp/t
#include <cstdio>
#include "face_logic.h"

static int fails = 0, checks = 0;
#define CHECK(c) do { checks++; if (!(c)) { fails++; std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #c); } } while (0)

using namespace proto;

struct Rig {
  face::Controller c;
  face::Inputs in;
  int servo = face::OPEN_STEPS;     // simulated servo position
  bool servoPowered = true;
  int load = 0;
  int obstacleAt = -1;              // closing stops here with high load
  Evt lastEvt = Evt(0);
  uint8_t lastArg = 0;
  bool fanFull = false;
  Rig() {
    in.co2 = 600; in.lastCo2Ok = 0;
    for (auto& f : in.fanRpm) f = 3000;
  }
  void step(int n = 1) {
    for (int i = 0; i < n; i++) {
      in.now += 20;
      in.lastCo2Ok = (in.co2 > 0 && !co2Dead) ? in.now : in.lastCo2Ok;
      in.pos = servoPowered ? servo : -1;
      in.load = (obstacleAt >= 0 && servo <= obstacleAt) ? 400 : 50;
      face::Output o = c.tick(in);
      if (o.evt) { lastEvt = o.evt; lastArg = o.evtArg; }
      if (o.fanFull) fanFull = true;
      if (o.writePos >= 0 && servoPowered) {
        servo = o.writePos;
        if (obstacleAt >= 0 && servo < obstacleAt) servo = obstacleAt;   // blocked
      }
    }
  }
  bool co2Dead = false;
};

static void closes_only_with_button() {
  Rig r; r.step(5);
  CHECK(r.c.state == FS_OPEN);
  CHECK(r.c.close(r.in) == A_BUTTON);
  r.in.btn = true;
  CHECK(r.c.close(r.in) == A_OK);
  r.step(100);
  CHECK(r.c.state == FS_CLOSED);
  CHECK(r.servo == 0);
}

static void release_button_stops() {
  Rig r; r.step(5); r.in.btn = true; r.c.close(r.in);
  r.step(10);
  r.in.btn = false;
  int at = r.servo;
  r.step(20);
  CHECK(r.servo == at);
  CHECK(r.c.state == FS_STOPPED);
  r.in.btn = true; r.step(20);
  CHECK(r.servo == at);                 // re-pressing alone does not resume: a new command is needed
}

static void stall_reverses() {
  Rig r; r.step(5); r.obstacleAt = 400; r.in.btn = true; r.c.close(r.in);
  r.step(60);
  CHECK(r.lastEvt == E_FACE_STALLED);
  r.step(60);
  CHECK(r.c.state == FS_OPEN);
}

static void co2_opens_and_blocks_close() {
  Rig r; r.step(5); r.in.btn = true; r.c.close(r.in); r.step(100);
  CHECK(r.c.state == FS_CLOSED);
  r.in.btn = false;
  r.in.co2 = 2600; r.step(1);
  CHECK(r.lastEvt == E_AUTO_OPEN && r.lastArg == W_CO2);
  CHECK(r.fanFull);
  r.step(100);
  CHECK(r.c.state == FS_OPEN);
  r.in.co2 = 1600; r.in.btn = true;
  CHECK(r.c.close(r.in) == A_UNSAFE);
}

static void fan_failure_opens_only_after_2s() {
  Rig r; r.step(5); r.in.btn = true; r.c.close(r.in); r.step(100); r.in.btn = false;
  r.in.fanRpm[2] = 0;
  r.step(50);                           // 1 s
  CHECK(r.c.state == FS_CLOSED);
  r.step(60);                           // > 2 s
  CHECK(r.lastArg == W_FAN);
  r.step(100);
  CHECK(r.c.state == FS_OPEN);
}

static void fan_failure_while_open_does_nothing() {
  Rig r; r.step(5); r.in.fanRpm[0] = 0; r.step(200);
  CHECK(r.lastEvt == 0);
  CHECK(r.c.state == FS_OPEN);
}

static void co2_sensor_silence_opens() {
  Rig r; r.step(5); r.in.btn = true; r.c.close(r.in); r.step(100); r.in.btn = false;
  r.co2Dead = true;
  r.step(14000 / 20);
  CHECK(r.c.state == FS_CLOSED);
  r.step(1500 / 20);
  CHECK(r.lastArg == W_SENSOR);
  r.in.btn = true;
  CHECK(r.c.close(r.in) == A_UNSAFE);
}

static void bus_silence_opens_and_blocks_close() {
  Rig r; r.step(5); r.in.btn = true; r.c.close(r.in); r.step(10);
  r.in.busSilent = true; r.step(1);
  CHECK(r.c.target == face::OPEN_STEPS);
  r.step(100);
  CHECK(r.c.state == FS_OPEN);
  CHECK(r.c.close(r.in) == A_UNSAFE);
}

static void estop_goes_limp_and_refuses_close() {
  Rig r; r.step(5);
  r.servoPowered = false; r.step(20);
  CHECK(r.c.state == FS_LIMP);
  r.in.btn = true;
  CHECK(r.c.close(r.in) == A_ESTOP);
  r.servoPowered = true; r.step(2);
  CHECK(r.c.state == FS_OPEN);
}

static void manual_release_detected() {
  Rig r; r.step(5); r.in.btn = true; r.c.close(r.in); r.step(100); r.in.btn = false;
  r.servo = 600;                        // wearer pulled the release lever
  r.step(1);
  CHECK(r.lastEvt == E_FACE_MANUAL);
  r.step(5);
  CHECK(r.servo == 600);                // controller does not fight the hand
}

static void open_always_works() {
  Rig r; r.step(5); r.in.btn = true; r.c.close(r.in); r.step(20);
  r.in.co2 = 9999; r.in.busSilent = true;
  r.c.open(W_NONE); r.step(100);
  CHECK(r.c.state == FS_OPEN);
}

int main() {
  closes_only_with_button();
  release_button_stops();
  stall_reverses();
  co2_opens_and_blocks_close();
  fan_failure_opens_only_after_2s();
  fan_failure_while_open_does_nothing();
  co2_sensor_silence_opens();
  bus_silence_opens_and_blocks_close();
  estop_goes_limp_and_refuses_close();
  manual_release_detected();
  open_always_works();
  std::printf("%d checks, %d failed\n", checks, fails);
  return fails ? 1 : 0;
}
