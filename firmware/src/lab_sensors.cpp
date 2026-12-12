#include "environment_sensors.h"
#include "lab_serial.h"

static EnvironmentSensors sensors(Wire);
static bool busReady = false;

static void scanBus() {
  if (!busReady) {
    Serial.println("I2C init failed. Check the board and reset.");
    return;
  }
  Serial.print("I2C scan, ACK addresses:");
  unsigned found = 0;
  for (uint8_t address = 0x08; address <= 0x77; ++address) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      Serial.printf(" 0x%02X", address);
      ++found;
    }
  }
  Serial.println(found ? "" : " none");
  Serial.println("DHT20: 0x38. The CdS light module is analog and does not appear on I2C.");
}

static void printSample(const EnvironmentSample& sample) {
  switch (sample.dhtStatus) {
    case Dht20Status::Ok:
      Serial.printf("DHT20: %.2f C, %.2f %%RH", sample.temperature, sample.humidity);
      break;
    case Dht20Status::Busy:
      Serial.print("DHT20: measurement still busy after 200 ms");
      break;
    case Dht20Status::CrcFailed:
      Serial.print("DHT20: CRC failed (check wiring and pull-ups)");
      break;
    default:
      Serial.print("DHT20: no response at 0x38");
  }
  Serial.print(" | ");
  if (sample.lightValid) {
    Serial.printf("Light AO GPIO%d: %u mV -> %.0f %% bright\n",
                  EnvironmentSensors::LIGHT_PIN, sample.lightMv, sample.light);
  } else {
    Serial.println("Light: disabled (DESK_LIGHT_PIN < 0)");
  }
}

void setup() {
  Serial.begin(115200);
  busReady = sensors.begin();
  Serial.printf("Desk Buddy sensor test. DHT20 SDA=GPIO11, SCL=GPIO12; light AO=GPIO%d; VCC=3.3 V.\n",
                EnvironmentSensors::LIGHT_PIN);
  Serial.println("s = scan I2C, m = read Wi-Fi STA MAC");
  printStationMac();
  scanBus();
}

void loop() {
  for (int budget = 0; budget < 8 && Serial.available(); ++budget) {
    const int key = Serial.read();
    if (key == 's' || key == 'S') scanBus();
    if (key == 'm' || key == 'M') printStationMac();
  }
  EnvironmentSample sample;
  if (sensors.poll(sample)) printSample(sample);
  delay(2);
}
