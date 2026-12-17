#pragma once
// Fake library boundary: tests exercise scheduling, validity and fault recovery.
// Pulse decoding/checksum are provided by the real pinned Adafruit library.
#include <cstdint>

constexpr uint8_t DHT22 = 22;
struct FakeDht22 {
  bool success = true;
  float temperature = 25.0f;
  float humidity = 50.0f;
  int begins = 0;
  int reads = 0;
  int temperatures = 0;
  int humidities = 0;
  bool forced = false;
  int pin = -1;
  int type = -1;
};
extern FakeDht22 dht;

class DHT {
 public:
  DHT(uint8_t pin, uint8_t type) { dht.pin = pin; dht.type = type; }
  void begin() { ++dht.begins; }
  bool read(bool force = false) {
    ++dht.reads;
    dht.forced = force;
    return dht.success;
  }
  float readTemperature() { ++dht.temperatures; return dht.temperature; }
  float readHumidity() { ++dht.humidities; return dht.humidity; }
};
