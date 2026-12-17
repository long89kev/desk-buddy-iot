#pragma once

#include <Arduino.h>
#include <DHT.h>

// DHT22/AM2302: single DATA wire with a pull-up to 3.3 V.
// CdS LM393 module: analog AO gives relative brightness, not lux.
#ifndef DESK_DHT_PIN
#define DESK_DHT_PIN 11
#endif
#ifndef DESK_LIGHT_PIN
#define DESK_LIGHT_PIN 4  // ADC1_CH3 on ESP32-S3.
#endif
#ifndef DESK_LIGHT_BRIGHT_IS_LOW
#define DESK_LIGHT_BRIGHT_IS_LOW 1
#endif

enum class Dht22Status : uint8_t {
  ReadFailed,  // Missing sensor, pulse timeout or checksum failure.
  InvalidValue,
  Ok,
};

struct EnvironmentSample {
  Dht22Status dhtStatus = Dht22Status::ReadFailed;
  bool climateValid = false;
  bool lightValid = false;
  float temperature = 0;  // degC
  float humidity = 0;     // %RH
  uint16_t lightMv = 0;
  float light = 0;        // Relative brightness: 0 = dark, 100 = bright.
};

class EnvironmentSensors {
 public:
  static constexpr int DHT_PIN = DESK_DHT_PIN;
  static constexpr int LIGHT_PIN = DESK_LIGHT_PIN;
  static constexpr uint32_t SAMPLE_PERIOD_MS = 2500;
  static constexpr uint32_t POWER_ON_MS = 2000;

  EnvironmentSensors() : dht_(DHT_PIN, DHT22) {}
  bool begin();
  bool poll(EnvironmentSample& sample);

 private:
  void readLight(EnvironmentSample& sample);

  DHT dht_;
  bool ready_ = false;
  bool sampled_ = false;
  uint32_t started_ = 0;
  uint32_t lastStart_ = 0;
};
