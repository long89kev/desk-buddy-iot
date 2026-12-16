// Exercise real relay helpers with captured GPIO calls, for either trigger polarity.
#include <cstdio>
#include <cstdlib>
#include <vector>
#include "relay_logic.h"

struct Call { bool output; uint8_t pin, value; };
static std::vector<Call> calls;
void digitalWrite(uint8_t pin, uint8_t value) { calls.push_back({false, pin, value}); }
void pinMode(uint8_t pin, uint8_t mode) { calls.push_back({true, pin, mode}); }
static void check(bool ok) { if (!ok) { std::puts("FAIL: relay GPIO or watchdog boundary"); std::exit(1); } }

int main() {
  initRelayOutputs();
  check(calls.size() == 8);
  for (uint8_t ch = 1; ch <= 4; ++ch) {
    const auto latch = calls[(ch - 1) * 2];
    const auto output = calls[(ch - 1) * 2 + 1];
    check(!latch.output && latch.pin == ch + 3);
    check(latch.value == (RELAY_ACTIVE_HIGH ? LOW : HIGH));
    check(output.output && output.pin == latch.pin && output.value == OUTPUT);
    relayWrite(ch, true);
    check(calls.back().pin == ch + 3 && calls.back().value == (RELAY_ACTIVE_HIGH ? HIGH : LOW));
    relayWrite(ch, false);
    check(calls.back().value == latch.value);
  }
  check(!elapsed(5099, 100, LINK_TIMEOUT_MS));
  check(elapsed(5100, 100, LINK_TIMEOUT_MS));
  // millis() wraps about every 49 days: timeout must still work across wrap.
  constexpr uint32_t beforeWrap = UINT32_MAX - 1000;
  check(!elapsed(uint32_t(beforeWrap + 4999), beforeWrap, LINK_TIMEOUT_MS));
  check(elapsed(uint32_t(beforeWrap + 5000), beforeWrap, LINK_TIMEOUT_MS));
  std::printf("PASS: relay boot order, four channels, polarity=%d and wraparound\n", RELAY_ACTIVE_HIGH);
}
