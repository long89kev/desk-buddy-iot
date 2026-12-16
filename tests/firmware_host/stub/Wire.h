#pragma once
// Fake I2C bus that behaves like one ASAIR DHT20 at address 0x38.
#include <cstdint>
#include <vector>

struct FakeDht20 {
  bool present = true;
  uint8_t status = 0x18;            // Calibrated, idle.
  uint8_t frame[7] = {};            // Returned by a 7-byte read.
  std::vector<std::vector<uint8_t>> writes;
  int statusReads = 0;
};
extern FakeDht20 dht;

class TwoWire {
 public:
  bool begin(int, int, uint32_t) { return true; }
  void setTimeOut(uint16_t) {}
  void beginTransmission(uint8_t address) { address_ = address; pending_.clear(); }
  size_t write(const uint8_t* bytes, size_t length) {
    pending_.assign(bytes, bytes + length);
    return length;
  }
  uint8_t endTransmission() {
    if (address_ != 0x38 || !dht.present) return 2;  // NACK on address.
    dht.writes.push_back(pending_);
    return 0;
  }
  uint8_t requestFrom(uint8_t address, uint8_t length) {
    rx_.clear();
    if (address != 0x38 || !dht.present) return 0;
    if (length == 1) {
      rx_.push_back(dht.status);
      ++dht.statusReads;
    } else if (length == 7) {
      rx_.assign(dht.frame, dht.frame + 7);
    } else {
      rx_.assign(length, 0x00);
      if (length == 3) { rx_[1] = 0x12; rx_[2] = 0x34; }  // Register contents to restore.
    }
    next_ = 0;
    return uint8_t(rx_.size());
  }
  int read() { return next_ < rx_.size() ? rx_[next_++] : -1; }

 private:
  uint8_t address_ = 0;
  std::vector<uint8_t> pending_;
  std::vector<uint8_t> rx_;
  size_t next_ = 0;
};
