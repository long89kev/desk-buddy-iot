#include "environment_sensors.h"
#include <cmath>

namespace {
constexpr uint8_t LIGHT_SAMPLES = 8;
constexpr float LIGHT_FULL_SCALE_MV = 3300.0f;
static_assert(EnvironmentSensors::DHT_PIN >= 0 && EnvironmentSensors::DHT_PIN <= 48,
              "Choose a valid ESP32-S3 DHT DATA GPIO");
static_assert(EnvironmentSensors::LIGHT_PIN < 0 ||
              (EnvironmentSensors::LIGHT_PIN >= 1 && EnvironmentSensors::LIGHT_PIN <= 10),
              "CdS must use ESP32-S3 ADC1 GPIO1-10, or -1 to disable");
static_assert(EnvironmentSensors::DHT_PIN != EnvironmentSensors::LIGHT_PIN,
              "DHT DATA and CdS AO need separate pins");
}

bool EnvironmentSensors::begin() {
  dht_.begin();
  if (LIGHT_PIN >= 0) analogSetPinAttenuation(LIGHT_PIN, ADC_11db);
  started_ = millis();
  sampled_ = false;
  ready_ = true;  // GPIO initialized; presence is determined by each read.
  return true;
}

void EnvironmentSensors::readLight(EnvironmentSample& sample) {
  if (LIGHT_PIN < 0) return;
  uint32_t total = 0;
  for (uint8_t i = 0; i < LIGHT_SAMPLES; ++i) total += analogReadMilliVolts(LIGHT_PIN);
  sample.lightMv = uint16_t(total / LIGHT_SAMPLES);
  float level = 100.0f * sample.lightMv / LIGHT_FULL_SCALE_MV;
  if (level > 100.0f) level = 100.0f;
  sample.light = DESK_LIGHT_BRIGHT_IS_LOW ? 100.0f - level : level;
  sample.lightValid = true;
}

bool EnvironmentSensors::poll(EnvironmentSample& sample) {
  if (!ready_) return false;
  const uint32_t now = millis();
  if ((!sampled_ && uint32_t(now - started_) < POWER_ON_MS) ||
      (sampled_ && uint32_t(now - lastStart_) < SAMPLE_PERIOD_MS)) return false;
  lastStart_ = now;
  sampled_ = true;

  EnvironmentSample result;
  // Our scheduler enforces >2 s between attempts. Force one fresh transaction;
  // both getters then decode that same cached frame, never an older success.
  // Adafruit DHT handles pulse timing and the DHT22 additive checksum.
  if (dht_.read(true)) {
    const float temperature = dht_.readTemperature();
    const float humidity = dht_.readHumidity();
    if (std::isfinite(temperature) && std::isfinite(humidity) &&
        temperature >= -40.0f && temperature <= 80.0f &&
        humidity >= 0.0f && humidity <= 100.0f) {
      result.dhtStatus = Dht22Status::Ok;
      result.climateValid = true;
      result.temperature = temperature;
      result.humidity = humidity;
    } else {
      result.dhtStatus = Dht22Status::InvalidValue;
    }
  }
  readLight(result);  // A DHT fault does not suppress the independent light input.
  sample = result;
  return true;
}
