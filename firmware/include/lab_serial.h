#pragma once

#include <Arduino.h>
#include <esp_mac.h>

inline void printStationMac() {
  uint8_t mac[6];
  if (esp_read_mac(mac, ESP_MAC_WIFI_STA) != ESP_OK) {
    Serial.println("Unable to read Wi-Fi STA MAC");
    return;
  }
  Serial.printf("Wi-Fi STA MAC: %02X:%02X:%02X:%02X:%02X:%02X\n",
                mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}
