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
| H01 | Cấp nguồn, reset bo relay không tải | Cả bốn kênh OFF khi boot; đo đúng nguồn module 5 V | 17/12/2026: người dùng đính chính module chưa có nguồn trong lượt thử đầu; xác nhận LED OFF trước đó chưa chứng minh OFF khi có nguồn. Chưa đo nguồn hoặc thử reset nhiều lần trên module đã cấp nguồn. |
| H02 | DHT22, ít nhất 10 mẫu | Nhiệt độ/độ ẩm cập nhật, thay đổi theo điều kiện, không có lỗi đọc kéo dài | 17/12/2026: VCC 3V3, đọc 12/12 mẫu hợp lệ trong 30 giây, 0 lỗi; baseline 31,1–31,2°C, 56,5–57,4 %RH. Lượt nhiệt sau đó làm ấm bằng tay lên 33,4°C rồi nguội tự nhiên xuống 31,9°C, nguồn hardware/simulated=false; còn đối chiếu nhiệt kế chuẩn. Evidence: `data/hardware-evidence/dht22-3v3-retest-20261217T110754Z.json` và `temperature-real-33-32-test-20261217.json`. |
| H03 | CdS: che, bình thường, rọi đèn | Mức tương đối 0–100 % thay đổi đúng chiều; không ghi đơn vị lux | Đạt chức năng 17/12/2026: người dùng thao tác che/rọi, agent đọc USB Serial. Baseline 1048–1249 mV (62–68%, 9 mẫu); che kín 2451–2517 mV (24–26%, 7 mẫu); rọi đèn 180–284 mV (91–95%, 11 mẫu). Cực tính hiện tại đúng. Evidence: `data/hardware-evidence/cds-acceptance-working-20261217.json`. Chưa hiệu chuẩn lux/độ chính xác. |
| H04 | Ghép MAC, hai bo cùng radio channel | S3 gateway và S3 relay cùng online bằng heartbeat thật | Đạt 17/12/2026: nạp yolo_uno/s3_relay, đúng MAC thật, channel 1; gateway hardware nhận desk-main và relay-s3 online, simulated=false; DHT22/CdS có telemetry. Cả 4 lệnh OFF qua gateway nhận ACK ESP-NOW. Evidence: `data/hardware-evidence/espnow-gateway-off-ack-20261217T124839Z.json`. |
| H05 | Bật/tắt lần lượt relay 1–4 không tải | Pending → ACK; GPIO và COM/NO đúng kênh; trạng thái cuối OFF | Đạt 17/12/2026: đủ 4 kênh ON/OFF qua gateway ACK, người dùng xác nhận LED/click và đo riêng từng COM–NO: ON kêu/gần 0 Ω, OFF OL/không kêu. Mỗi kênh giữ ON 8 giây; cuối cả bốn OFF. Chưa thử tải. Evidence tổng hợp: `data/hardware-evidence/relay-contact-acceptance-20261217.json`. |
| H06 | Tắt gateway/rút USB bridge khi đang ON | Các relay nhả trong khoảng watchdog 5 giây; đo và ghi thời gian | Đạt ca dừng gateway 17/12/2026: không tải kênh 1 OFF sau 4,965 giây; có LED kênh 1 + quạt kênh 2 cùng ON, heartbeat báo cả hai OFF sau 4.602 giây từ SIGINT. Người dùng xác nhận LED tắt/quạt giảm tốc rồi dừng, nguồn giữ nguyên. Chưa thử rút USB bridge hoặc cả 4 kênh ON. Evidence có tải: `data/hardware-evidence/watchdog-loaded-ch1-ch2-20261217T134214Z.json`. |
| H07 | Mất nguồn relay / mất ESP-NOW | Offline, từ chối lệnh mới; pending timeout; không báo ACK giả | Chưa thử |
| H08 | Khôi phục link/restart gateway | Không chạy lại lệnh cũ; trạng thái được cập nhật bằng frame mới | Đạt ca restart sau watchdog không tải và có LED/quạt, 17/12/2026: hai bo online bằng frame mới, cả bốn state OFF; không cần lệnh OFF cứu hộ, người dùng xác nhận tải không tự bật lại. Chưa phủ mọi lỗi pending/reconnect. Evidence có tải: `data/hardware-evidence/watchdog-loaded-ch1-ch2-20261217T134214Z.json`. |
| H09 | Nối tải DC sau H01–H08 | Đèn/quạt chạy đúng; nguồn không sụt gây reset; thử lại mất link | 17/12/2026: LED kênh 1 và quạt kênh 2 ON/OFF có tải đúng; watchdog khi hai tải ON báo cả hai OFF sau 4,602 giây, người dùng xác nhận tắt và không tự bật sau restart. Sự cố LED phát sinh sau thử được người dùng xác nhận do dây, đã chạy lại. Chưa đo dòng/áp/xung hoặc độ bền; quạt chưa có diode ngoài; H01/H07 còn mở. Evidence: `data/hardware-evidence/load-functional-acceptance-20261217.json`. |
| H10 | CoreIOT với `relay-s3` | Có Latest telemetry, RPC bốn kênh ACK, realtime cập nhật | Đạt một phần 17/12: TLS 8883, telemetry thật, cloud RPC tải kênh 1/2 và reported state/realtime đạt; cloud RPC kênh 3/4 chưa thử |
| H11 | Nhiệt độ vượt 30 rồi về ≤29 | Alarm tạo/clear; nhận Web notification, ghi rõ thời gian và nguồn | Đạt một chu kỳ thật ở ngưỡng thử >33/≤32°C ngày 17/12: lên 33,4°C tạo alarm/thông báo 21:28:01, người dùng xác nhận nhận; nguội tự nhiên ≤32°C clear 21:31:32. Đã khôi phục 30/29°C, export đối chiếu đạt. Chưa thử vật lý về ≤29°C hoặc nhiều chu kỳ. Evidence: `data/hardware-evidence/temperature-real-33-32-test-20261217.json`. |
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
