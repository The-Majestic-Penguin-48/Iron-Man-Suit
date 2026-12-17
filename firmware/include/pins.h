// Pin map for ESP32-S3-DevKitC-1-N8R8 (CMP-003 / CMP-004).
// Avoided: GPIO0/3/45/46 (strapping), 19/20 (native USB), 26-32 (flash), 33-37 (octal PSRAM on N8R8).
// Every input from a switch uses INPUT_PULLUP and is wired so a broken wire reads as the SAFE state.
#pragma once

// common to all boards
#define PIN_CAN_TX 4        // -> SN65HVD230 D (CMP-005)
#define PIN_CAN_RX 5        // <- SN65HVD230 R
#define PIN_SDA 8           // STEMMA QT / Qwiic bus
#define PIN_SCL 9

#if defined(ROLE_HUB)
#define PIN_ESTOP_SENSE 1   // PWR-009 3rd NC contact to GND (contacts 1+2 cut LED5/S6 VIN). LOW = released (normal); HIGH = pressed OR wire broken
#define PIN_BACKFAN_PWM_A 10  // CLG-003 x2, 25 kHz PWM
#define PIN_BACKFAN_PWM_B 11
#define PIN_BACKFAN_TACH_A 12 // open collector, 10k pull-up to 3V3
#define PIN_BACKFAN_TACH_B 13
#endif

#if defined(ROLE_HELMET)
// Waveshare Bus Servo Adapter (A) (ACT-002), 1 Mbps. Per the Waveshare wiki its pins are labelled
// from the host's side: wire ESP32 TX -> adapter "TX" and ESP32 RX -> adapter "RX" (not crossed),
// with the adapter's jumper in position A. If PING gets no reply, swap the two wires and retry.
#define PIN_SERVO_TX 17
#define PIN_SERVO_RX 18
#define PIN_FAN_PWM_0 10    // CLG-002 intake L
#define PIN_FAN_PWM_1 11    // intake R
#define PIN_FAN_PWM_2 12    // exhaust L
#define PIN_FAN_PWM_3 13    // exhaust R
#define PIN_FAN_TACH_0 14   // 10k pull-ups to 3V3 on all tach lines
#define PIN_FAN_TACH_1 15
#define PIN_FAN_TACH_2 16
#define PIN_FAN_TACH_3 21
#define PIN_CLOSE_BTN 1     // HLM-005 NO button to GND. LOW = held. Broken wire = not held = cannot close
#define PIN_EYES 2          // HLM-003 SK6812 via 74AHCT125 (LGT-004)
#define PIN_SDA2 6          // second I2C bus just for the MLX90640 (HLM-002), read on core 0
#define PIN_SCL2 7
#endif

#if defined(ROLE_CHEST)
#define PIN_SERVO_TX 17     // shoulder pods bus (ACT-003)
#define PIN_SERVO_RX 18
#define PIN_REACTOR 10      // LGT-001 ring 24
#define PIN_ACCENT 11       // LGT-002 chest seams
#define PIN_BOOTS 12        // LGT-006 two rings 12, daisy-chained (24 px) via leg harness
#endif

#if defined(ROLE_ARM)
#define PIN_PALM 10         // LGT-003 ring 16
#define PIN_ACCENT 11       // LGT-002 forearm segment
#define PIN_FSR 1           // SEN-006 FSR402 + 10k to GND divider, ADC1_CH0
#endif
