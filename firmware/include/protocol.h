// Suit CAN protocol, shared by the hub (CMP-003) and the four body nodes (CMP-004).
// The Jetson side of the same protocol is jarvis/jarvis/hub.py (JSON lines over USB).
//
// Bus: classic CAN 2.0A, 11-bit IDs, 500 kbit/s, SN65HVD230 transceivers (CMP-005),
// 120 ohm termination at the hub and at the HELMET node (the two ends of the trunk).
//
// ID layout: id = (type << 4) | node.  Lower id wins arbitration, so SAFE frames beat
// commands, which beat acknowledgements, events, heartbeats and telemetry.
#pragma once
#include <stdint.h>
#include <string.h>

namespace proto {

enum Node : uint8_t { HUB = 0, HELMET = 1, CHEST = 2, ARM_L = 3, ARM_R = 4, ALL = 0xF };
static const char* const NODE_NAMES[] = {"HUB", "HELMET", "CHEST", "ARM_L", "ARM_R"};
static const uint8_t NODE_COUNT = 5;

enum Type : uint8_t {
  T_SAFE = 0x0,   // hub -> all: go to safe state. data[0] = SafeWhy
  T_CMD  = 0x1,   // hub -> node: data[0]=seq data[1]=Cmd data[2..] args
  T_ACK  = 0x2,   // node -> hub: data[0]=seq data[1]=ok(1/0) data[2]=AckErr
  T_EVT  = 0x3,   // node -> hub: data[0]=Evt data[1..] details
  T_HB   = 0x4,   // everyone, every HB_PERIOD_MS: data[0..3]=uptime ms, data[4]=flags
  T_TEL1 = 0x5,   // node telemetry pages (layouts below)
  T_TEL2 = 0x6,
  T_TEL3 = 0x7,
};

inline uint16_t canId(Type t, uint8_t node) { return (uint16_t(t) << 4) | (node & 0xF); }
inline Type typeOf(uint16_t id) { return Type((id >> 4) & 0x7F); }
inline uint8_t nodeOf(uint16_t id) { return id & 0xF; }

enum Cmd : uint8_t { C_FACE = 1, C_FAN = 2, C_LED = 3, C_PODS = 4, C_EYES = 5 };
enum FaceArg : uint8_t { F_STOP = 0, F_OPEN = 1, F_CLOSE = 2 };
enum PodArg : uint8_t { P_STOP = 0, P_UP = 1, P_DOWN = 2 };
// LED args: data[2]=LedMode data[3]=level 0..255 data[4]=zone (node-specific, 0 = all)
enum LedMode : uint8_t { M_OFF = 0, M_IDLE, M_PULSE, M_BOOT, M_REPULSOR, M_ALERT, M_SOLID };
static const char* const LED_MODE_NAMES[] = {"off", "idle", "pulse", "boot", "repulsor", "alert", "solid"};

enum AckErr : uint8_t { A_OK = 0, A_BUTTON = 1, A_ESTOP = 2, A_BADARG = 3, A_STALL = 4, A_UNKNOWN = 5, A_UNSAFE = 6 };
static const char* const ACK_ERR_NAMES[] = {"", "button_not_held", "estop", "bad_arg", "stalled", "unknown_cmd", "unsafe"};

enum Evt : uint8_t {
  E_FACE_STALLED = 1, E_FACE_MANUAL = 2, E_ESTOP = 3, E_FALL = 4, E_AUTO_OPEN = 5,
  E_SENSOR_FAIL = 6, E_PALM = 7, E_BOOT = 8, E_POD_STALLED = 9,
};
static const char* const EVT_NAMES[] = {"", "face_stalled", "face_manual_release", "estop", "fall", "auto_open",
                                        "sensor_fail", "palm", "boot", "pod_stalled"};
enum Why : uint8_t { W_NONE = 0, W_CO2 = 1, W_FAN = 2, W_BUS = 3, W_HOST = 4, W_SENSOR = 5, W_ESTOP = 6 };
static const char* const WHY_NAMES[] = {"", "co2", "fan", "bus_silent", "host_lost", "sensor", "estop"};

enum FaceState : uint8_t { FS_UNKNOWN = 0, FS_OPEN, FS_CLOSED, FS_OPENING, FS_CLOSING, FS_STOPPED, FS_LIMP };
static const char* const FACE_NAMES[] = {"UNKNOWN", "OPEN", "CLOSED", "OPENING", "CLOSING", "STOPPED", "LIMP"};

// ---- timing (ms)
static const uint32_t HB_PERIOD_MS = 200;
static const uint32_t TEL_PERIOD_MS = 500;
static const uint32_t BUS_SILENT_MS = 500;     // node: no hub heartbeat for this long -> safe state
static const uint32_t HOST_TIMEOUT_MS = 1000;  // hub: no Jetson ping for this long -> broadcast SAFE

// ---- safety thresholds enforced in firmware (mirror jarvis/config.yaml; firmware is the last word)
static const uint16_t CO2_OPEN_PPM = 2500;
static const uint16_t CO2_CLOSE_BLOCK_PPM = 1500;  // refuse to close at/above this
static const uint16_t FAN_MIN_RPM = 500;
static const uint8_t FAN_MIN_DUTY_PCT = 30;        // fans never commanded below this

// ---- telemetry layouts (little endian)
// HELMET TEL1: u16 co2_ppm | u8 FaceState | u8 face_pos_deg | u8 face_load_pct | u8 btn_close | u8 flags | u8 why_last_open
// HELMET TEL2: u16 fan_rpm[4]
// HELMET TEL3: i16 thermal_max_c10 | i16 yaw_d10 | i16 pitch_d10 | i16 roll_d10
// CHEST  TEL1: i16 t_ext_c100 | u8 rh_ext | u16 p_hpa | i16 t_int_c100 | u8 rh_int
// CHEST  TEL2: u8 pods_state(0 down,1 up,2 moving,3 stalled) | u8 pod_load_pct | u8 flags
// ARM    TEL1: u16 fsr_raw | i16 yaw_d10 | i16 pitch_d10 | i16 roll_d10
// flags bit0 = sensor fault, bit1 = estop seen (servo bus dead), bit2 = bus-silent safe state active

inline void put16(uint8_t* p, uint16_t v) { p[0] = v & 0xFF; p[1] = v >> 8; }
inline uint16_t get16(const uint8_t* p) { return uint16_t(p[0]) | (uint16_t(p[1]) << 8); }
inline void put32(uint8_t* p, uint32_t v) { for (int i = 0; i < 4; i++) p[i] = (v >> (8 * i)) & 0xFF; }
inline uint32_t get32(const uint8_t* p) { return uint32_t(p[0]) | (uint32_t(p[1]) << 8) | (uint32_t(p[2]) << 16) | (uint32_t(p[3]) << 24); }

}  // namespace proto
