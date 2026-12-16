# Nghiệm thu hai ESP32-S3

Trạng thái ban đầu 09/12/2026: **chưa chạy các ca dưới đây trên bo thật**.
Cập nhật 16/12/2026 (Bảo): build 5 target PlatformIO và host test trên PC đã đạt (xem mục cuối);
các ca H01–H12 vẫn **chưa thử** vì chưa nạp và đo trên bo thật.
Người phụ trách: Trần Ngọc Bảo. Long kiểm tra gateway/MQTT; Phúc kiểm tra UI/CoreIOT/AI.
Điền ngày, người thực hiện, kết quả và đường dẫn minh chứng sau khi làm; không đánh dấu theo kết quả mô phỏng.

Cấu hình: S3 cảm biến (`yolo_uno`, `desk-main`) ↔ ESP-NOW ↔ S3 relay (`s3_relay`, `relay-s3`).
Module relay 4 kênh 5 V, jumper H, GPIO4–7. Dây: [WIRING_S3_RELAY.md](../firmware/WIRING_S3_RELAY.md).

| Mã | Ca thử | Tiêu chí đạt | Kết quả / người / ngày / minh chứng |
| --- | --- | --- | --- |
| H01 | Cấp nguồn, reset bo relay không tải | Cả bốn kênh OFF khi boot; đo đúng nguồn module 5 V | Chưa thử |
| H02 | DHT20, ít nhất 10 mẫu | Nhiệt độ/độ ẩm cập nhật, thay đổi theo điều kiện, không có CRC lỗi kéo dài | Chưa thử |
| H03 | CdS: che, bình thường, rọi đèn | Mức tương đối 0–100 % thay đổi đúng chiều; không ghi đơn vị lux | Chưa thử |
| H04 | Ghép MAC, hai bo cùng radio channel | S3 gateway và S3 relay cùng online bằng heartbeat thật | Chưa thử |
| H05 | Bật/tắt lần lượt relay 1–4 không tải | Pending → ACK; GPIO và COM/NO đúng kênh; trạng thái cuối OFF | Chưa thử |
| H06 | Tắt gateway/rút USB bridge khi đang ON | Các relay nhả trong khoảng watchdog 5 giây; đo và ghi thời gian | Chưa thử |
| H07 | Mất nguồn relay / mất ESP-NOW | Offline, từ chối lệnh mới; pending timeout; không báo ACK giả | Chưa thử |
| H08 | Khôi phục link/restart gateway | Không chạy lại lệnh cũ; trạng thái được cập nhật bằng frame mới | Chưa thử |
| H09 | Nối tải DC sau H01–H08 | Đèn/quạt chạy đúng; nguồn không sụt gây reset; thử lại mất link | Chưa thử |
| H10 | CoreIOT với `relay-s3` | Có Latest telemetry, RPC bốn kênh ACK, realtime cập nhật | Chưa thử |
| H11 | Nhiệt độ vượt 30 rồi về ≤29 | Alarm tạo/clear; nhận Web notification, ghi rõ thời gian và nguồn | Chưa thử |
| H12 | Webcam có người/rời bàn/lỗi hình | Đúng nhãn live; mất hình → unknown; auto-off chỉ khi được bật và có ACK | Chưa thử |

Quan sát relay thật hoặc đo tiếp điểm để bổ sung cho ACK GPIO. Script hỗ trợ không tự đo tiếp điểm:

```powershell
python -m tools.verify_hardware --help
```

Mẫu ghi số đo: thời gian, điều kiện, nhiệt độ °C, độ ẩm %RH, mức sáng tương đối %, trạng thái
relay 1–4, thời gian lệnh→ACK, ghi chú. Không đưa token hoặc ảnh webcam riêng tư vào repo.

## Kiểm tra trên PC (không thay thế các ca H01–H12)

| Ngày | Người | Lệnh | Kết quả |
| --- | --- | --- | --- |
| 12/12/2026 | Trần Ngọc Bảo | `python -m platformio run -d firmware` với 5 env (`yolo_uno`, `s3_relay`, `yolo_uno_demo`, `yolo_lab_sensors`, `s3_lab_relays`) | 5/5 SUCCESS, không cảnh báo |
| 16/12/2026 | Trần Ngọc Bảo | `python tests/firmware_host/run.py --require-compiler` (g++ 15.2.0, MSYS2) | DHT20 + CdS: all checks passed; relay polarity=1 và polarity=0: PASS (boot OFF trước `pinMode`, bốn kênh GPIO4–7, millis rollover) |

Host test dùng stub `Arduino.h`/`Wire.h`: chứng minh logic giải mã, CRC, thứ tự khởi tạo GPIO và
mốc watchdog, không chứng minh mức điện áp, tiếp điểm relay hay tải thật.
