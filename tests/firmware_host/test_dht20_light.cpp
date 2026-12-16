// Host test for firmware/src/environment_sensors.cpp (DHT20 + CdS light module).
// Build and run:  python tests/firmware_host/run.py
#include <cmath>
#include <cstdio>
#include <cstdlib>

#include "environment_sensors.h"

uint32_t fakeMillis = 0;
uint32_t fakeAdcMv = 0;
int fakeAdcPin = -1;
FakeDht20 dht;

static int failures = 0;
#define CHECK(cond)                                                     \
  do {                                                                  \
    if (!(cond)) {                                                      \
      std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #cond);       \
      ++failures;                                                       \
    }                                                                   \
  } while (0)
#define NEAR(a, b) CHECK(std::fabs((a) - (b)) < 0.01)

// Independent CRC-8 (poly 0x31, init 0xFF), anchored to the known vector 0xBEEF -> 0x92.
static uint8_t refCrc(const uint8_t* d, int n) {
  uint8_t c = 0xFF;
  for (int i = 0; i < n; ++i) {
    c ^= d[i];
    for (int b = 0; b < 8; ++b) c = (c & 0x80) ? uint8_t(c << 1) ^ 0x31 : uint8_t(c << 1);
  }
  return c;
}

static void setFrame(uint8_t status, uint32_t rawHumidity, uint32_t rawTemperature, bool goodCrc = true) {
  dht.frame[0] = status;
  dht.frame[1] = uint8_t(rawHumidity >> 12);
  dht.frame[2] = uint8_t(rawHumidity >> 4);
  dht.frame[3] = uint8_t((rawHumidity & 0x0F) << 4 | (rawTemperature >> 16 & 0x0F));
  dht.frame[4] = uint8_t(rawTemperature >> 8);
  dht.frame[5] = uint8_t(rawTemperature);
  dht.frame[6] = refCrc(dht.frame, 6) ^ (goodCrc ? 0 : 0xFF);
}

static void reset() {
  fakeMillis = 0;
  fakeAdcMv = 1650;
  dht = FakeDht20{};
}

// Drive poll() forward 1 ms at a time until it returns a sample or the deadline passes.
static bool runUntil(EnvironmentSensors& s, EnvironmentSample& out, uint32_t deadline) {
  while (fakeMillis <= deadline) {
    if (s.poll(out)) return true;
    ++fakeMillis;
  }
  return false;
}

int main() {
  const uint8_t vector[] = {0xBE, 0xEF};
  CHECK(refCrc(vector, 2) == 0x92);

  {  // Normal reading: 50 %RH, 25 C; first sample waits for power-on and 80 ms conversion.
    reset();
    TwoWire bus;
    EnvironmentSensors s(bus);
    CHECK(s.begin());
    setFrame(0x18, 0x80000, 0x60000);
    EnvironmentSample out;
    CHECK(runUntil(s, out, 1000));
    CHECK(fakeMillis >= 150 + 80);
    CHECK(out.dhtStatus == Dht20Status::Ok);
    CHECK(out.climateValid);
    NEAR(out.humidity, 50.0);
    NEAR(out.temperature, 25.0);
    CHECK(dht.writes.size() == 1);
    CHECK((dht.writes[0] == std::vector<uint8_t>{0xAC, 0x33, 0x00}));
    CHECK(fakeAdcPin == EnvironmentSensors::LIGHT_PIN);
    CHECK(out.lightValid);
    CHECK(out.lightMv == 1650);
    NEAR(out.light, 50.0);

    // Next sample is not taken before the 2 s period.
    const uint32_t first = fakeMillis;
    CHECK(runUntil(s, out, first + 3000));
    CHECK(fakeMillis - first >= 2000 - 80);
  }

  {  // Extremes of the formulas: raw 0 -> 0 %RH / -50 C; raw max -> ~100 %RH / ~150 C.
    reset();
    TwoWire bus;
    EnvironmentSensors s(bus);
    s.begin();
    setFrame(0x18, 0, 0);
    EnvironmentSample out;
    CHECK(runUntil(s, out, 1000));
    NEAR(out.humidity, 0.0);
    NEAR(out.temperature, -50.0);
    setFrame(0x18, 0xFFFFF, 0xFFFFF);
    CHECK(runUntil(s, out, fakeMillis + 3000));
    CHECK(std::fabs(out.humidity - 100.0 * 0xFFFFF / 1048576.0) < 0.001);
    CHECK(std::fabs(out.temperature - (200.0 * 0xFFFFF / 1048576.0 - 50)) < 0.001);
  }

  {  // Every raw bit lands in the right place: decode back to the exact 20-bit raw values.
    reset();
    TwoWire bus;
    EnvironmentSensors s(bus);
    s.begin();
    const uint32_t rawH = 0x12345, rawT = 0xABCDE;
    setFrame(0x18, rawH, rawT);
    EnvironmentSample out;
    CHECK(runUntil(s, out, 1000));
    CHECK(std::lround(out.humidity * 1048576.0 / 100.0) == long(rawH));
    CHECK(std::lround((out.temperature + 50.0) * 1048576.0 / 200.0) == long(rawT));
  }

  {  // Status 0x1C has both calibration bits set -> no register reset.
    reset();
    dht.status = 0x1C;
    TwoWire bus;
    EnvironmentSensors s(bus);
    s.begin();
    setFrame(0x18, 0x80000, 0x60000);
    EnvironmentSample out;
    CHECK(runUntil(s, out, 1000));
    CHECK(dht.writes.size() == 1);
  }

  for (const uint8_t status : {uint8_t(0x08), uint8_t(0x10), uint8_t(0x00)}) {
    // Uncalibrated status (bit 3/4 not both set) -> reset registers 0x1B, 0x1C, 0x1E first.
    reset();
    dht.status = status;
    TwoWire bus;
    EnvironmentSensors s(bus);
    s.begin();
    setFrame(0x18, 0x80000, 0x60000);
    EnvironmentSample out;
    CHECK(runUntil(s, out, 1000));
    CHECK(dht.writes.size() == 7);
    if (dht.writes.size() == 7) {
      const uint8_t regs[] = {0x1B, 0x1C, 0x1E};
      for (int i = 0; i < 3; ++i) {
        CHECK((dht.writes[2 * i] == std::vector<uint8_t>{regs[i], 0x00, 0x00}));
        CHECK((dht.writes[2 * i + 1] == std::vector<uint8_t>{uint8_t(0xB0 | regs[i]), 0x12, 0x34}));
      }
      CHECK((dht.writes[6] == std::vector<uint8_t>{0xAC, 0x33, 0x00}));
    }
    CHECK(out.dhtStatus == Dht20Status::Ok);
  }

  {  // Busy bit stays set -> keep polling, give up after 200 ms with Busy and no climate values.
    reset();
    TwoWire bus;
    EnvironmentSensors s(bus);
    s.begin();
    setFrame(0x98, 0x80000, 0x60000);
    EnvironmentSample out;
    CHECK(runUntil(s, out, 1000));
    CHECK(fakeMillis >= 150 + 200);
    CHECK(out.dhtStatus == Dht20Status::Busy);
    CHECK(!out.climateValid);
    CHECK(out.lightValid);
  }

  {  // Busy for a while, then done: the sample comes from the finished frame.
    reset();
    TwoWire bus;
    EnvironmentSensors s(bus);
    s.begin();
    setFrame(0x98, 0x80000, 0x60000);
    EnvironmentSample out;
    bool got = false;
    while (fakeMillis <= 1000 && !(got = s.poll(out))) {
      ++fakeMillis;
      if (fakeMillis == 150 + 120) setFrame(0x18, 0x40000, 0x50000);
    }
    CHECK(got);
    CHECK(out.dhtStatus == Dht20Status::Ok);
    NEAR(out.humidity, 25.0);
    NEAR(out.temperature, 200.0 * 0x50000 / 1048576.0 - 50);
  }

  {  // Corrupted CRC -> CrcFailed, climate rejected, light still reported.
    reset();
    TwoWire bus;
    EnvironmentSensors s(bus);
    s.begin();
    setFrame(0x18, 0x80000, 0x60000, false);
    EnvironmentSample out;
    CHECK(runUntil(s, out, 1000));
    CHECK(out.dhtStatus == Dht20Status::CrcFailed);
    CHECK(!out.climateValid);
    CHECK(out.lightValid);
  }

  {  // No DHT20 on the bus -> NoResponse, no trigger written, light still reported.
    reset();
    dht.present = false;
    TwoWire bus;
    EnvironmentSensors s(bus);
    s.begin();
    EnvironmentSample out;
    CHECK(runUntil(s, out, 1000));
    CHECK(out.dhtStatus == Dht20Status::NoResponse);
    CHECK(!out.climateValid);
    CHECK(dht.writes.empty());
    CHECK(out.lightValid);
  }

  {  // Light mapping with DESK_LIGHT_BRIGHT_IS_LOW=1: low AO voltage = bright.
    const uint32_t mv[] = {0, 3300, 825, 3500};
    const double pct[] = {100, 0, 75, 0};  // Above full scale clamps to dark.
    for (int i = 0; i < 4; ++i) {
      reset();
      fakeAdcMv = mv[i];
      TwoWire bus;
      EnvironmentSensors s(bus);
      s.begin();
      setFrame(0x18, 0x80000, 0x60000);
      EnvironmentSample out;
      CHECK(runUntil(s, out, 1000));
      NEAR(out.light, pct[i]);
    }
  }

  if (failures) {
    std::printf("%d check(s) failed\n", failures);
    return 1;
  }
  std::printf("DHT20 + light host test: all checks passed\n");
  return 0;
}
