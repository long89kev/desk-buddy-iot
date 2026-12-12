# Test lab: hai ESP32-S3

## 1. Chuẩn bị và cổng USB

Cả hai bo là YD-ESP32-S3, không dùng bo C3. Dùng cổng USB native cho Serial CDC.

```powershell
$DeskPio = Join-Path $env:USERPROFILE '.platformio/penv/Scripts/pio.exe'
& $DeskPio device list
$YoloPort = 'COM5'   # thay bằng cổng bo cảm biến
$RelayPort = 'COM6'  # thay bằng cổng bo relay
```

Đóng monitor trước khi nạp hoặc mở gateway. Rút nguồn khi đổi dây.

## 2. Test riêng DHT20 và module quang trở

Nạp firmware kiểm tra vào bo ESP32‑S3 bridge. Có thể cắm từng cảm biến riêng, rồi cắm cả hai.

```powershell
& $DeskPio run -d firmware -e yolo_lab_sensors -t upload --upload-port $YoloPort
& $DeskPio device monitor --port $YoloPort --baud 115200
```

Đấu dây, **tất cả cấp 3,3 V**:

| Cảm biến | Chân cảm biến → chân ESP32‑S3 |
| --- | --- |
| DHT20 (I²C, 0x38) | `VDD → 3V3`, `GND → GND`, `SDA → GPIO11`, `SCL → GPIO12`. Theo datasheet, nhìn mặt có lưới, từ trái sang là VDD, SDA, GND, SCL; kiểm tra lại trên linh kiện. DHT20 chân rời không có điện trở kéo lên: nối thêm 4,7 kΩ từ SDA lên 3V3 và từ SCL lên 3V3. |
| Module quang trở CdS (LM393) | `VCC → 3V3`, `GND → GND`, `AO → GPIO4`. Chân `DO` không dùng. **Không cấp 5 V**: khi đó AO có thể lên 5 V và hỏng chân GPIO. |

GPIO4 thuộc ADC1. Không đổi sang chân ADC2 (GPIO11–20), vì ADC2 không đọc được khi Wi‑Fi/ESP‑NOW đang chạy. Muốn đổi chân, thêm `-D DESK_LIGHT_PIN=<số chân ADC1, GPIO1–10>` vào `build_flags`.

| Nối hoặc thao tác | Kết quả cần thấy |
| --- | --- |
| Gõ `s` trong Serial Monitor | DHT20 có địa chỉ `0x38`. Module quang trở là analog nên không hiện trong danh sách I²C. |
| Cắm riêng DHT20 | `DHT20: ... C, ... %RH` cập nhật mỗi 2 giây. Hà hơi vào cảm biến thì độ ẩm tăng. |
| Chưa cắm DHT20 | `DHT20: no response at 0x38`. |
| Cắm module quang trở | `Light AO GPIO4: ... mV -> ... % bright`. Che cảm biến thì % giảm, rọi đèn thì % tăng. |
| Che mà % lại **tăng** | Module của bạn đảo chiều. Thêm `-D DESK_LIGHT_BRIGHT_IS_LOW=0` vào `build_flags` của `env:yolo_uno`, rồi nạp lại. |
| Gõ `m` | Ghi lại `Wi-Fi STA MAC` của bo bridge để ghép cặp. |

`light` là mức sáng **tương đối** 0–100 %, tính từ điện áp AO, không phải lux. Số phụ thuộc biến trở trên module và từng quang trở, nên chỉ dùng để so sáng/tối, không so được với máy đo lux. Khi chân AO để hở, firmware vẫn đọc ra một con số vô nghĩa, vì ADC không biết có module hay không.

Rút USB trước khi đổi dây. Khi cắm lại, kiểm tra lại COM nếu Windows đổi số cổng. Nếu báo `CRC failed` hoặc `busy`, kiểm tra lại điện trở kéo lên, dây SDA/SCL và nguồn.

## 3. Relay S3 và ghép cặp

Làm theo [WIRING_S3_RELAY.md](WIRING_S3_RELAY.md): test relay không tải, lấy MAC,
điền `YOLO_PEER_MAC`/`RELAY_PEER_MAC` vào `include/config.local.h`, nạp `yolo_uno`
và `s3_relay`, chạy gateway với USB của bo cảm biến.

## 4. Nghiệm thu toàn hệ thống

Hoàn thành [hardware-acceptance.md](../docs/hardware-acceptance.md), ghi ngày/người thử
và minh chứng. ACK là xác nhận GPIO; cần kiểm tiếp điểm và tải riêng.
