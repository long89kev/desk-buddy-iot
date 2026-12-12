#include "lab_serial.h"
#include "relay_logic.h"

static constexpr uint32_t PULSE_MS = 2000;
static uint8_t activeChannel = 0;
static uint32_t pulseStarted = 0;


static void allOff() {
  for (uint8_t ch = 1; ch <= 4; ++ch) relayWrite(ch, false);
  activeChannel = 0;
  Serial.println("OUT1-OUT4 OFF");
}

static void printHelp() {
  Serial.println("1-4 = pulse one relay for 2 s; 0 = all OFF; m = Wi-Fi STA MAC; ? = help");
}

static void pulseRelay(uint8_t channel) {
  if (activeChannel) {
    Serial.println("Wait for OFF or send 0 before testing another relay.");
    return;
  }
  activeChannel = channel;
  const uint8_t pin = RELAY_PINS[channel - 1];
  relayWrite(channel, true);
  pulseStarted = millis();
  Serial.printf("OUT%u (GPIO%u) ON for 2 s\n", channel, pin);
}

void setup() {
  initRelayOutputs();
  Serial.begin(115200);
  Serial.println("Desk Buddy relay bench test. Outputs start OFF.");
  printStationMac();
  printHelp();
}

void loop() {
  const uint32_t now = millis();
  if (activeChannel && elapsed(now, pulseStarted, PULSE_MS)) allOff();

  if (Serial.available()) {
    const int key = Serial.read();
    if (key == '0') {
      allOff();
    } else if (key == 'm' || key == 'M') {
      printStationMac();
    } else if (key == '?') {
      printHelp();
    } else if (key >= '1' && key <= '4') {
      pulseRelay(uint8_t(key - '0'));
    }
  }
  delay(2);
}
