// LED effects shared by all nodes. Effects are light only (the "repulsor" is a brief brightening
// of a ring). Global brightness is capped to keep LED5 current and heat inside the power budget
// in docs/ENGINEERING_CALCS.md.
#pragma once
#include <Adafruit_NeoPixel.h>
#include "protocol.h"

#ifndef LED_MAX_BRIGHTNESS
#define LED_MAX_BRIGHTNESS 150   // of 255; ~60 % cap
#endif

struct Zone {
  Adafruit_NeoPixel strip;
  uint8_t r, g, b;
  proto::LedMode mode = proto::M_IDLE;
  uint8_t level = 90;          // 0..255 requested
  uint32_t modeStart = 0;
  uint8_t cap;                 // hard brightness ceiling for this zone, 0..255 (never above LED_MAX_BRIGHTNESS)

  Zone(uint16_t n, int pin, uint8_t r_, uint8_t g_, uint8_t b_, neoPixelType t = NEO_GRB + NEO_KHZ800,
       uint8_t cap_ = LED_MAX_BRIGHTNESS)
      : strip(n, pin, t), r(r_), g(g_), b(b_), cap(cap_ < LED_MAX_BRIGHTNESS ? cap_ : LED_MAX_BRIGHTNESS) {}

  void begin() { strip.begin(); strip.clear(); strip.show(); }

  void set(proto::LedMode m, uint8_t lvl) { mode = m; level = lvl; modeStart = millis(); }

  void render() {
    uint32_t t = millis() - modeStart;
    float k = 0;
    uint16_t n = strip.numPixels();
    uint16_t lit = n;
    switch (mode) {
      case proto::M_OFF: k = 0; break;
      case proto::M_IDLE: case proto::M_SOLID: k = 1; break;
      case proto::M_PULSE: k = 0.55f + 0.45f * sinf(t * 0.0021f); break;   // ~3 s breathing
      case proto::M_BOOT: lit = min<uint32_t>(n, t / 60 + 1); k = 1; if (t > 60u * n + 500) set(proto::M_IDLE, level); break;
      case proto::M_REPULSOR:          // 150 ms rise, 1.35 s fade, then back to idle
        k = t < 150 ? 0.4f + 0.6f * t / 150.0f : (t < 1500 ? 1.0f - 0.6f * (t - 150) / 1350.0f : 0.4f);
        if (t >= 1500) set(proto::M_IDLE, level / 2);
        break;
      case proto::M_ALERT: k = ((t / 700) % 2) ? 1.0f : 0.25f; break;      // slow blink, 0.7 Hz (no strobe)
    }
    uint16_t bright = uint16_t(k * level * cap / 255);
    uint8_t rr = r, gg = g, bb = b;
    if (mode == proto::M_ALERT) { rr = 255; gg = 120; bb = 0; }
    for (uint16_t i = 0; i < n; i++) {
      if (i < lit) strip.setPixelColor(i, rr * bright / 255, gg * bright / 255, bb * bright / 255);
      else strip.setPixelColor(i, 0);
    }
    strip.show();
  }
};
