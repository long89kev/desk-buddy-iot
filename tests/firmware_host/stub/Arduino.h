#pragma once
// Minimal Arduino stand-in so firmware/src/environment_sensors.cpp compiles on a PC.
#include <cstddef>
#include <cstdint>

constexpr uint8_t LOW = 0, HIGH = 1, OUTPUT = 1;
void digitalWrite(uint8_t pin, uint8_t value);
void pinMode(uint8_t pin, uint8_t mode);

extern uint32_t fakeMillis;
extern uint32_t fakeAdcMv;
extern int fakeAdcPin;

inline uint32_t millis() { return fakeMillis; }
inline void delay(uint32_t ms) { fakeMillis += ms; }

enum adc_attenuation_t { ADC_0db, ADC_2_5db, ADC_6db, ADC_11db };
inline void analogSetPinAttenuation(uint8_t, adc_attenuation_t) {}
inline uint32_t analogReadMilliVolts(uint8_t pin) {
  fakeAdcPin = pin;
  return fakeAdcMv;
}
