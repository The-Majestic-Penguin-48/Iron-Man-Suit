# Suit firmware (ESP32-S3)

One PlatformIO project builds all five boards. Every board is an ESP32-S3-DevKitC-1-N8R8
(CMP-003 hub, CMP-004 nodes).

| Env | Board | Source | What it runs |
|---|---|---|---|
| `hub` | CMP-003 (back module) | `src/hub.cpp` | USB JSON ↔ CAN bridge, INA260 ×3, rear ToF, E-stop sense, back fans, Jetson watchdog |
| `helmet` | CMP-004 #1 | `src/helmet.cpp` | faceplate servos (hold-to-close, stall reverse), 4 fans + tach, SCD41 CO2, eye LEDs, IMU, thermal camera |
| `chest` | CMP-004 #2 | `src/chest.cpp` | arc reactor, accent strip, boot rings, BME688 ×2, shoulder-pod servos |
| `arm_l` / `arm_r` | CMP-004 #3/#4 | `src/arm.cpp` | palm ring, forearm accent, palm FSR (light-only repulsor effect), IMU, fall hint |

Shared headers in `include/`: `protocol.h` (CAN IDs, commands, telemetry layout, thresholds),
`pins.h` (pin map), `canbus.h` (TWAI driver wrapper), `stservo.h` (Feetech STS bus servo driver),
`leds.h` (effects with a global brightness cap), `node_common.h` (node runtime + bus watchdog).

## Build and flash

```bash
pip install platformio
```

```bash
cd firmware && pio run
```

```bash
pio run -e helmet -t upload --upload-port /dev/ttyACM1
```

Host tests of the faceplate/breathing logic (`include/face_logic.h`, no hardware needed):

```bash
g++ -std=c++17 -Wall -I include test/host/test_face_logic.cpp -o face_test && ./face_test
```

Status: all five environments **compile** (Arduino-ESP32 core via `espressif32@6.9.0`, checked
2026-12-17) and the 32 host checks pass. Nothing has run on hardware yet. Still to confirm on the
bench: FSR thresholds, eye strip type (RGB vs RGBW), STS register map and adapter echo (`STS_ECHO`).

## Servo calibration (S35–S37)

Servo end positions are stored in the node's flash (NVS), not in the code. Open the node's USB serial
console (`pio device monitor`) and type:

| Command | Effect |
|---|---|
| `cal show` | stored positions, live positions and loads |
| `torque off` | servos limp: move the mechanism by hand |
| `cal closed` | store current positions as closed (faceplate) / stowed (pods) |
| `cal open` | store current positions as open / raised |
| `torque on` | servos hold again |
| `cal reset` | forget calibration |

An uncalibrated helmet keeps its servos limp and refuses to close; uncalibrated pods never move.

## Safety logic in firmware (the layer that works without the Jetson)

| Condition | Where | Reaction |
|---|---|---|
| Close requested without HLM-005 held | helmet | refused (`button_not_held`) |
| HLM-005 released while closing | helmet | stop where it is |
| Load > 20 % for 150 ms while closing | helmet | reverse to OPEN, event `face_stalled` |
| CO2 ≥ 2500 ppm | helmet | OPEN, fans 100 %, event `auto_open why=co2` |
| CO2 ≥ 1500 ppm, CO2 sensor quiet > 15 s, or bus silent | helmet | close refused (`unsafe`) |
| Any fan < 500 rpm for 2 s with faceplate not fully open | helmet | OPEN (`fan`) |
| CO2 sensor quiet > 15 s with faceplate not fully open | helmet | OPEN (`sensor`) |
| No hub heartbeat for 500 ms | every node | safe state (helmet OPEN, pods stow, lights dim) |
| Jetson silent for 1 s | hub | broadcasts SAFE `host_lost` every second |
| E-stop pressed or sense wire broken | hub + hardware | hardware cuts LED5 and S6; hub refuses light/move commands |
| Servo bus not answering (S6 cut) | helmet | state `LIMP`; open detent (ACT-004) holds an open faceplate |
| Power-up | helmet / chest | faceplate opens, pods stow |

Opening is never refused and never rate-limited at any layer.

## Wiring summary

| Signal | Hub | Helmet | Chest | Arm |
|---|---|---|---|---|
| CAN TX / RX (SN65HVD230) | 4 / 5 | 4 / 5 | 4 / 5 | 4 / 5 |
| I2C SDA / SCL | 8 / 9 (INA260 0x40/0x41/0x44, VL53L1X 0x29) | 8 / 9 (SCD41 0x62, BNO085 0x4A) | 8 / 9 (BME688 0x77 ext, 0x76 int) | 8 / 9 (BNO085 0x4A) |
| 2nd I2C | – | 6 / 7 (MLX90640 0x33) | – | – |
| Servo UART TX / RX | – | 17 / 18 | 17 / 18 | – |
| LED data (via 74AHCT125) | – | 2 eyes | 10 reactor, 11 accent, 12 boots | 10 palm, 11 accent |
| Fans PWM / tach | 10, 11 / 12, 13 | 10–13 / 14, 15, 16, 21 | – | – |
| Switch inputs (pull-up) | 1 E-stop sense | 1 close button | – | – |
| Analog | – | – | – | 1 FSR divider |

Termination: 120 Ω at the hub and at the helmet node (the two ends of the trunk).
Tach lines need 10 kΩ pull-ups to 3.3 V (open-collector outputs on Noctua PWM fans).
Servo UART to the Waveshare Bus Servo Adapter (A): **TX→TX, RX→RX** (its labels are host-side per the
[Waveshare wiki](https://www.waveshare.com/wiki/Bus_Servo_Adapter_%28A%29)), jumper in position A. If a PING
gets no reply, swap the pair. Then check `STS_ECHO` (stservo.h): print raw RX after a PING; if your own
6 transmitted bytes come back first, build with `-DSTS_ECHO=1`.

## Protocol

See `include/protocol.h`. The Jetson speaks JSON lines to the hub; the format is documented in
`jarvis/jarvis/hub.py` and `jarvis/jarvis/state.py`. `jarvis/tests/test_protocol_sync.py` checks
that the names and thresholds on both sides match.
