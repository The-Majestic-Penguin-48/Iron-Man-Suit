// Thin wrapper over the ESP-IDF TWAI (CAN) driver available in the Arduino-ESP32 core.
#pragma once
#include <Arduino.h>
#include "driver/twai.h"
#include "protocol.h"
#include "pins.h"

namespace canbus {

inline bool begin() {
  twai_general_config_t g = TWAI_GENERAL_CONFIG_DEFAULT((gpio_num_t)PIN_CAN_TX, (gpio_num_t)PIN_CAN_RX, TWAI_MODE_NORMAL);
  g.tx_queue_len = 16;
  g.rx_queue_len = 32;
  twai_timing_config_t t = TWAI_TIMING_CONFIG_500KBITS();
  twai_filter_config_t f = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  if (twai_driver_install(&g, &t, &f) != ESP_OK) return false;
  return twai_start() == ESP_OK;
}

inline bool send(proto::Type type, uint8_t node, const uint8_t* data, uint8_t len) {
  twai_message_t m = {};
  m.identifier = proto::canId(type, node);
  m.data_length_code = len > 8 ? 8 : len;
  memcpy(m.data, data, m.data_length_code);
  return twai_transmit(&m, pdMS_TO_TICKS(2)) == ESP_OK;
}

inline bool receive(twai_message_t& m) { return twai_receive(&m, 0) == ESP_OK; }

// Recover from bus-off (e.g. after the helmet umbilical was unplugged and re-plugged).
inline void service() {
  twai_status_info_t s;
  if (twai_get_status_info(&s) != ESP_OK) return;
  if (s.state == TWAI_STATE_BUS_OFF) twai_initiate_recovery();
  else if (s.state == TWAI_STATE_STOPPED) twai_start();
}

inline void heartbeat(uint8_t node, uint8_t flags) {
  uint8_t d[5];
  proto::put32(d, millis());
  d[4] = flags;
  send(proto::T_HB, node, d, 5);
}

}  // namespace canbus
