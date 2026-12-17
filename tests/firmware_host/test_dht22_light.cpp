#include <cmath>
#include <cstdio>
#include <limits>
#include "environment_sensors.h"

uint32_t fakeMillis = 0;
uint32_t fakeAdcMv = 1650;
int fakeAdcPin = -1;
FakeDht22 dht;
static int failures = 0;
#define CHECK(cond) do { if (!(cond)) { \
  std::printf("FAIL line %d: %s\n", __LINE__, #cond); ++failures; } } while (0)
#define NEAR(a, b) CHECK(std::fabs((a) - (b)) < 0.01)

static void reset(uint32_t now = 0) {
  fakeMillis = now;
  fakeAdcMv = 1650;
  dht = FakeDht22{};
}

int main() {
  { // No read before begin or warm-up; both values belong to one fresh frame.
    reset();
    EnvironmentSensors sensors;
    EnvironmentSample out;
    CHECK(!sensors.poll(out));
    CHECK(sensors.begin());
    CHECK(dht.pin == EnvironmentSensors::DHT_PIN && dht.type == DHT22);
    CHECK(dht.begins == 1);
    fakeMillis = 1999;
    CHECK(!sensors.poll(out));
    CHECK(dht.reads == 0);
    fakeMillis = 2000;
    CHECK(sensors.poll(out));
    CHECK(out.climateValid && out.dhtStatus == Dht22Status::Ok);
    NEAR(out.temperature, 25);
    NEAR(out.humidity, 50);
    CHECK(dht.reads == 1 && dht.forced);
    CHECK(dht.temperatures == 1 && dht.humidities == 1);
    fakeMillis = 4499;
    CHECK(!sensors.poll(out));
    fakeMillis = 4500;
    CHECK(sensors.poll(out));
    CHECK(dht.reads == 2);

    // A failed read after success must not republish the previous climate.
    dht.success = false;
    fakeMillis += 2500;
    CHECK(sensors.poll(out));
    CHECK(!out.climateValid && out.dhtStatus == Dht22Status::ReadFailed);
    CHECK(out.lightValid == (EnvironmentSensors::LIGHT_PIN >= 0));
    CHECK(out.temperature == 0 && out.humidity == 0);
    CHECK(dht.temperatures == 2 && dht.humidities == 2);
    dht.success = true;
    dht.temperature = -12.3f;
    fakeMillis += 2500;
    CHECK(sensors.poll(out) && out.climateValid);
    NEAR(out.temperature, -12.3);
  }
  { // Missing device from the start still permits the independent light input.
    reset(); dht.success = false;
    EnvironmentSensors sensors; sensors.begin();
    fakeMillis = 2000;
    EnvironmentSample out;
    CHECK(sensors.poll(out) && !out.climateValid);
    CHECK(out.lightValid == (EnvironmentSensors::LIGHT_PIN >= 0));
    CHECK(dht.temperatures == 0 && dht.humidities == 0);
  }
  { // Reject corrupt/out-of-range/NaN values; accept documented boundaries.
    const float nan = std::numeric_limits<float>::quiet_NaN();
    const float inf = std::numeric_limits<float>::infinity();
    const float temps[] = {nan, inf, -40.1f, 80.1f, 25, 25, 25, -40, 80};
    const float hums[] = {50, 50, 50, 50, nan, -0.1f, 100.1f, 0, 100};
    for (int i = 0; i < 9; ++i) {
      reset(); dht.temperature = temps[i]; dht.humidity = hums[i];
      EnvironmentSensors sensors; sensors.begin(); fakeMillis = 2000;
      EnvironmentSample out;
      CHECK(sensors.poll(out));
      CHECK(out.climateValid == (i >= 7));
      CHECK(out.dhtStatus == (i >= 7 ? Dht22Status::Ok : Dht22Status::InvalidValue));
      CHECK(out.lightValid == (EnvironmentSensors::LIGHT_PIN >= 0));
    }
  }
  { // Power-on and sample interval must work across millis() wraparound.
    reset(UINT32_MAX - 1000);
    EnvironmentSensors sensors; sensors.begin();
    EnvironmentSample out;
    fakeMillis += 1999; CHECK(!sensors.poll(out));
    ++fakeMillis; CHECK(sensors.poll(out));
    fakeMillis += 2499; CHECK(!sensors.poll(out));
    ++fakeMillis; CHECK(sensors.poll(out));
    CHECK(dht.reads == 2);
  }
  { // Analog scaling, clamp, disabled input and configurable polarity.
    const uint32_t mv[] = {0, 3300, 825, 3500};
    const float level[] = {0, 100, 25, 100};
    for (int i = 0; i < 4; ++i) {
      reset(); fakeAdcMv = mv[i];
      EnvironmentSensors sensors; sensors.begin(); fakeMillis = 2000;
      EnvironmentSample out; CHECK(sensors.poll(out));
      CHECK(out.lightValid == (EnvironmentSensors::LIGHT_PIN >= 0));
      if (out.lightValid) {
        CHECK(fakeAdcPin == EnvironmentSensors::LIGHT_PIN);
        NEAR(out.light, DESK_LIGHT_BRIGHT_IS_LOW ? 100 - level[i] : level[i]);
      }
    }
  }
  std::printf("DHT22 + light host checks: %s\n", failures ? "FAILED" : "passed");
  return failures ? 1 : 0;
}
