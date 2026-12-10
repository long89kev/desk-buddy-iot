#pragma once

#include <Arduino.h>
#include <Wire.h>

// Real DeskBuddy input sensors:
// - ASAIR DHT20 temperature/humidity, I2C address 0x38.
// - LM393 CdS (photoresistor) module, analog AO pin read by ADC1.
//   A CdS module gives a relative brightness, not lux.

#ifndef DESK_LIGHT_PIN
#define DESK_LIGHT_PIN 4  // ADC1_CH3. ADC2 pins do not work while Wi-Fi/ESP-NOW is on.
#endif
#ifndef DESK_LIGHT_BRIGHT_IS_LOW
#define DESK_LIGHT_BRIGHT_IS_LOW 1  // Common LM393 CdS modules: more light -> lower AO voltage.
#endif

enum class Dht20Status : uint8_t {
  NoResponse,   // No ACK at 0x38.
  Busy,         // Measurement did not finish in time.
  CrcFailed,    // Data arrived but CRC-8 did not match.
  Ok,
};

struct EnvironmentSample {
  Dht20Status dhtStatus = Dht20Status::NoResponse;
  bool climateValid = false;
  bool lightValid = false;
  float temperature = 0;   // degC
  float humidity = 0;      // %RH
  uint16_t lightMv = 0;    // Raw AO voltage at the ADC pin.
  float light = 0;         // Relative brightness, 0 = dark, 100 = bright.
};

class EnvironmentSensors {
 public:
  explicit EnvironmentSensors(TwoWire& bus) : bus_(bus) {}

  static constexpr int SDA_PIN = 11;
  static constexpr int SCL_PIN = 12;
  static constexpr int LIGHT_PIN = DESK_LIGHT_PIN;
  static constexpr uint8_t DHT20_ADDRESS = 0x38;
  static constexpr uint32_t SAMPLE_PERIOD_MS = 2000;

  bool begin();
  bool poll(EnvironmentSample& sample);

 private:
  bool write(const uint8_t* bytes, uint8_t length);
  bool read(uint8_t* bytes, uint8_t length);
  bool readStatus(uint8_t& status);
  void resetRegister(uint8_t reg);
  bool startConversion();
  void readLight(EnvironmentSample& sample);

  TwoWire& bus_;
  bool ready_ = false;
  bool waiting_ = false;
  bool triggered_ = false;
  uint32_t lastStart_ = 0;
  uint32_t commandsSent_ = 0;
};
