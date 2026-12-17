#include "environment_sensors.h"
#include "lab_serial.h"

static EnvironmentSensors sensors;

static void printWiring() {
  Serial.printf("DHT22 DATA=GPIO%d, VCC=3V3, GND=GND; pull DATA up to 3V3 with 10k ohm if absent on module.\n",
                EnvironmentSensors::DHT_PIN);
  Serial.printf("CdS AO=GPIO%d, VCC=3V3, GND=GND.\n", EnvironmentSensors::LIGHT_PIN);
  Serial.println("DHT22 is NOT I2C. First read after 2 s, then every 2.5 s.");
}

static void printSample(const EnvironmentSample& sample) {
  switch (sample.dhtStatus) {
    case Dht22Status::Ok:
      Serial.printf("DHT22: %.2f C, %.2f %%RH", sample.temperature, sample.humidity);
      break;
    case Dht22Status::InvalidValue:
      Serial.print("DHT22: invalid reading (NaN or outside sensor range)");
      break;
    default:
      Serial.print("DHT22: read failed (check DATA, 3V3, GND and pull-up)");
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
  sensors.begin();
  Serial.println("Desk Buddy DHT22 + CdS sensor test. w = wiring, m = Wi-Fi STA MAC");
  printWiring();
  printStationMac();
}

void loop() {
  for (int budget = 0; budget < 8 && Serial.available(); ++budget) {
    const int key = Serial.read();
    if (key == 'w' || key == 'W') printWiring();
    if (key == 'm' || key == 'M') printStationMac();
  }
  EnvironmentSample sample;
  if (sensors.poll(sample)) printSample(sample);
  delay(2);
}
