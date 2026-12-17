# Firmware: hai ESP32-S3

- `yolo_uno`: bo S3 cảm biến/USB bridge; DHT22 và CdS.
- `s3_relay`: bo S3 điều khiển module relay 4 kênh 5 V, jumper H, GPIO4–7.
- `yolo_uno_demo`: dữ liệu tổng hợp có cờ simulated.
- `yolo_lab_sensors`, `s3_lab_relays`: test riêng linh kiện qua Serial.

Không còn target C3. ID node là `desk-main` và `relay-s3`. Hai bo dùng ESP-NOW unicast,
cùng radio channel, MAC peer tường minh. Bo bridge không tự tạo ACK thay bo relay.
Relay khởi tạo OFF và watchdog tắt tất cả sau 5 giây mất liên lạc.
ACK xác nhận GPIO, không đo tiếp điểm hay công suất tải.

## Build không cần bo

Cài PlatformIO Core, rồi chạy từ thư mục repo:

```powershell
.\firmware\build.ps1 -Demo -Lab
# Hoặc trên Windows/Linux/macOS:
pio run -d firmware -e yolo_uno -e s3_relay -e yolo_uno_demo -e yolo_lab_sensors -e s3_lab_relays
```

Pin nền tảng `espressif32@6.12.0`, ArduinoJson `6.21.5`, Adafruit DHT `1.4.6`, Unified Sensor `1.1.15`; callback ESP-NOW dùng Arduino ESP32 2.x.
Image flash 4 MB cho các biến thể S3 đang dùng. Build không upload. `build.ps1` tạo binary
và SHA-256 ở `releases/`; PlatformIO upload nạp đủ bootloader/partition/app.
Không nạp application image riêng vào địa chỉ 0.

## Cấu hình khi có bo

1. [LAB.md](LAB.md): test DHT22/CdS và lấy Wi-Fi STA MAC.
2. [WIRING_S3_RELAY.md](WIRING_S3_RELAY.md): test relay không tải, kiểm nguồn và dây.
3. Copy `include/config.example.h` → `include/config.local.h`.
4. `YOLO_PEER_MAC` = MAC bo cảm biến; `RELAY_PEER_MAC` = MAC bo relay; cùng channel.
5. Build/nạp `yolo_uno` cho bo 1, `s3_relay` cho bo 2; chạy gateway với USB bo 1.
6. Hoàn thành [nghiệm thu](../docs/hardware-acceptance.md).

MAC bằng 0 cố ý vô hiệu radio; bản build trước khi ghép MAC chưa điều khiển được bo thật.
ESP-NOW hiện dùng MAC allowlist, không mã hóa/xác thực cho triển khai ngoài lab.
Nguồn và GPIO phải đúng hướng dẫn; phần cứng chưa được nghiệm thu chỉ bằng compile/host test.

Cấu hình DHT22: DATA GPIO11, VCC 3V3, GND; GPIO12 bỏ trống. Hướng dẫn Linux: [ASSEMBLY-LINUX.md](../docs/ASSEMBLY-LINUX.md).
Binary build trước 17/12/2026 dùng DHT20; hãy build/upload lại từ source hiện tại.
