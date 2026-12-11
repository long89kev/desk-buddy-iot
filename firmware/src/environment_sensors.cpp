#include "environment_sensors.h"

// DHT20 sequence per the ASAIR DHT20 datasheet:
// wait >=100 ms after power-on, read status; if (status & 0x18) != 0x18 reset
// registers 0x1B/0x1C/0x1E; trigger with 0xAC 0x33 0x00; wait 80 ms; read
// status + 5 data bytes + CRC-8 (poly 0x31, init 0xFF) while status bit 7 is 0.

namespace {

constexpr uint32_t POWER_ON_MS = 150;
constexpr uint32_t CONVERSION_MS = 80;
constexpr uint32_t BUSY_TIMEOUT_MS = 200;
constexpr uint8_t LIGHT_SAMPLES = 8;
constexpr float LIGHT_FULL_SCALE_MV = 3300.0f;  // Module must be powered from 3.3 V.

uint8_t crc8(const uint8_t* bytes, uint8_t length) {
  uint8_t crc = 0xFF;
  for (uint8_t i = 0; i < length; ++i) {
    crc ^= bytes[i];
    for (int bit = 0; bit < 8; ++bit) {
      const bool topBit = (crc & 0x80) != 0;
      crc <<= 1;
      if (topBit) crc ^= 0x31;
    }
  }
  return crc;
}

}  // namespace

bool EnvironmentSensors::begin() {
  ready_ = bus_.begin(SDA_PIN, SCL_PIN, 100000);
  bus_.setTimeOut(20);
  if (LIGHT_PIN >= 0) analogSetPinAttenuation(LIGHT_PIN, ADC_11db);
  waiting_ = false;
  lastStart_ = millis() - SAMPLE_PERIOD_MS;
  return ready_;
}

bool EnvironmentSensors::write(const uint8_t* bytes, uint8_t length) {
  bus_.beginTransmission(DHT20_ADDRESS);
  bus_.write(bytes, length);
  return bus_.endTransmission() == 0;
}

bool EnvironmentSensors::read(uint8_t* bytes, uint8_t length) {
  if (bus_.requestFrom(DHT20_ADDRESS, length) != length) return false;
  for (uint8_t i = 0; i < length; ++i) {
    const int value = bus_.read();
    if (value < 0) return false;
    bytes[i] = uint8_t(value);
  }
  return true;
}

bool EnvironmentSensors::readStatus(uint8_t& status) {
  return read(&status, 1);
}

void EnvironmentSensors::resetRegister(uint8_t reg) {
  const uint8_t select[] = {reg, 0x00, 0x00};
  uint8_t value[3] = {};
  write(select, sizeof(select));
  delay(5);
  read(value, sizeof(value));
  delay(10);
  const uint8_t restore[] = {uint8_t(0xB0 | reg), value[1], value[2]};
  write(restore, sizeof(restore));
}

bool EnvironmentSensors::startConversion() {
  uint8_t status = 0;
  if (!readStatus(status)) return false;
  if ((status & 0x18) != 0x18) {
    resetRegister(0x1B);
    resetRegister(0x1C);
    resetRegister(0x1E);
    delay(10);
  }
  constexpr uint8_t trigger[] = {0xAC, 0x33, 0x00};
  return write(trigger, sizeof(trigger));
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
  if (!waiting_) {
    if (now < POWER_ON_MS || now - lastStart_ < SAMPLE_PERIOD_MS) return false;
    lastStart_ = now;
    triggered_ = startConversion();
    commandsSent_ = millis();
    waiting_ = true;
    return false;
  }
  if (now - commandsSent_ < CONVERSION_MS) return false;

  EnvironmentSample result;
  uint8_t data[7];
  if (triggered_ && read(data, sizeof(data))) {
    if (data[0] & 0x80) {
      if (now - commandsSent_ < BUSY_TIMEOUT_MS) return false;  // Still converting; check again.
      result.dhtStatus = Dht20Status::Busy;
    } else if (crc8(data, 6) != data[6]) {
      result.dhtStatus = Dht20Status::CrcFailed;
    } else {
      const uint32_t rawHumidity = uint32_t(data[1]) << 12 | uint32_t(data[2]) << 4 | data[3] >> 4;
      const uint32_t rawTemperature = uint32_t(data[3] & 0x0F) << 16 | uint32_t(data[4]) << 8 | data[5];
      result.dhtStatus = Dht20Status::Ok;
      result.climateValid = true;
      result.humidity = rawHumidity * (100.0f / 1048576.0f);
      result.temperature = rawTemperature * (200.0f / 1048576.0f) - 50.0f;
    }
  }
  waiting_ = false;
  readLight(result);
  sample = result;
  return true;
}
