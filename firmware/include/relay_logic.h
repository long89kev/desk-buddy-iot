#pragma once
#include <Arduino.h>

// Relay outputs are raw GPIO numbers, not Arduino D aliases.
// - s3_relay: YD-ESP32-S3 driving a separate 5 V 4-channel module (IN1-IN4), GPIO4-7.
//   GPIO4-7 are on the same header as 3V3/5V/GND and are not strapping,
//   USB, flash or octal-PSRAM pins on any S3 variant (MCN4/MCN16/N16R8).
#ifndef RELAY_PIN_1
#define RELAY_PIN_1 4
#endif
#ifndef RELAY_PIN_2
#define RELAY_PIN_2 5
#endif
#ifndef RELAY_PIN_3
#define RELAY_PIN_3 6
#endif
#ifndef RELAY_PIN_4
#define RELAY_PIN_4 7
#endif

// 1 = relay closes when IN is HIGH (module jumper set to H). Recommended:
// while the ESP32 is in reset/boot the pins are not driven HIGH, so relays stay open.
// 0 = low-level trigger (jumper L). Only use with a module whose IN accepts 3.3 V logic.
#ifndef RELAY_ACTIVE_HIGH
#define RELAY_ACTIVE_HIGH 1
#endif

static constexpr uint8_t RELAY_PINS[4] = {RELAY_PIN_1, RELAY_PIN_2, RELAY_PIN_3, RELAY_PIN_4};
static constexpr uint8_t RELAY_ON_LEVEL = RELAY_ACTIVE_HIGH ? HIGH : LOW;
static constexpr uint8_t RELAY_OFF_LEVEL = RELAY_ACTIVE_HIGH ? LOW : HIGH;
static constexpr uint32_t LINK_TIMEOUT_MS = 5000;
static inline bool elapsed(uint32_t now, uint32_t then, uint32_t period) { return uint32_t(now - then) >= period; }

// channel is 1-based (1..4).
inline void relayWrite(uint8_t channel, bool on) {
  digitalWrite(RELAY_PINS[channel - 1], on ? RELAY_ON_LEVEL : RELAY_OFF_LEVEL);
}

inline void initRelayOutputs() {
  // Set the output latch to OFF before enabling GPIO output, so no channel pulses at boot.
  for (uint8_t pin : RELAY_PINS) {
    digitalWrite(pin, RELAY_OFF_LEVEL);
    pinMode(pin, OUTPUT);
  }
}
