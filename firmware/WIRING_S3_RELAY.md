# Đi dây: 2× YD-ESP32-S3 + relay 4 kênh 5 V

Cấu hình hai bo ESP32-S3, chốt ngày 08/12 và cập nhật ID ngày 09/12/2026:

| Bo | Vai trò | Firmware | Nối với |
| --- | --- | --- | --- |
| **Bo 1** – YD-ESP32-S3 | Đọc DHT22 + CdS, làm cầu ESP-NOW | `yolo_uno` | Laptop qua USB (gateway) |
| **Bo 2** – YD-ESP32-S3 | Điều khiển relay | `s3_relay` | Module relay 4 kênh 5 V, nguồn USB riêng |

Module relay: **cuộn hút 5 V (SRD-05VDC)**, có **jumper chọn H/L**. Tải: **DC thấp áp**, ví dụ quạt hoặc dải LED 12 V.

Trên gateway, firmware và CoreIOT, bo 2 dùng ID **`relay-s3`**. Import gói dashboard mới để cập nhật alias.

```text
Laptop ──USB── Bo 1 (S3: DHT22 + CdS) ⇅ ESP-NOW ⇅ Bo 2 (S3) ──GPIO4-7──▶ IN1-IN4 relay 5 V
                                                                          COM/NO ──▶ tải 12 V DC
```

## 1. Bo 1 – cảm biến DHT22 (cập nhật 17/12/2026)

Đấu dây giống [LAB.md mục 2](LAB.md#2-test-riêng-dht22-và-module-quang-trở). Mọi chân cảm biến đều cấp **3,3 V**.

| Linh kiện | Nối vào bo 1 |
| --- | --- |
| DHT22 module 3 chân | `+ / VCC → 3V3`, `DATA / OUT / S → GPIO11`, `− / GND → GND`. Theo nhãn trên module, không đoán vị trí chân. GPIO12 để trống. Nếu module chưa có pull-up, thêm 10 kΩ giữa DATA và 3V3. |
| Module CdS | VCC → **3V3** (không cấp 5 V), GND → GND, AO → GPIO4; DO bỏ trống |

Bo YD-ESP32-S3 có 2 cổng USB-C. Firmware gửi dữ liệu qua cổng **USB native** (chữ `USB`), không qua cổng `COM`. Hãy cắm laptop vào cổng `USB` và dùng số COM của cổng này cho gateway.

## 2. Bo 2 – module relay

| Chân bo 2 | Chân module relay | Ghi chú |
| --- | --- | --- |
| `5V` | `DC+` / `VCC` | Xem mục 3 về nguồn |
| `GND` | `DC−` / `GND` | Bắt buộc chung GND với bo 2 |
| `GPIO4` | `IN1` | Relay kênh 1 |
| `GPIO5` | `IN2` | Relay kênh 2 |
| `GPIO6` | `IN3` | Relay kênh 3 |
| `GPIO7` | `IN4` | Relay kênh 4 |

- **Đặt tất cả jumper H/L ở `H`** (kích mức cao). Firmware `s3_relay` build với `RELAY_ACTIVE_HIGH=1`: GPIO = 3,3 V thì relay hút. Khi ESP32 đang reset hoặc khởi động, chân chưa được kéo lên cao nên relay nhả. Như vậy an toàn hơn đặt `L`.
- GPIO4–7 nằm cùng hàng chân với 3V3/5V/GND. Chúng không phải chân strapping, USB, flash hay PSRAM trên cả 3 biến thể bo (MCN4/MCN16/N16R8).
- Nếu buộc phải dùng mức `L`, build lại với `-D RELAY_ACTIVE_HIGH=0`. Lưu ý: nhiều module 5 V kích mức thấp không tắt hẳn được bằng logic 3,3 V.
- Muốn đổi chân thì thêm `-D RELAY_PIN_1=<gpio>` … `RELAY_PIN_4` vào `build_flags` của `env:s3_relay`.

## 3. Nguồn

**Không cấp 12 V vào module.** Đây là module 5 V. Nguồn 12 V chỉ đi qua tiếp điểm relay để nuôi tải (mục 4). Chữ “10A 250VAC / 30VDC” là định mức tiếp điểm, không phải điện áp nguồn module.

Ước tính dòng: mỗi cuộn SRD-05VDC hút khoảng 70–75 mA, cộng thêm LED và opto. Khi bật cả 4 kênh, module cần khoảng 0,3–0,35 A, còn ESP32-S3 lúc phát ESP-NOW cần đến khoảng 0,3 A. Tổng có thể vượt 500 mA của một cổng USB laptop.

1. Cấp nguồn cho bo 2 bằng **sạc USB 5 V ≥ 1 A** (nên dùng 2 A) cắm vào cổng USB-C. Bo 2 không cần cắm laptop khi chạy, vì lệnh đến qua ESP-NOW.
2. Cắm sạc rồi **đo chân `5V` so với `GND` trên bo 2 bằng đồng hồ**:
   - Nếu được **≥ 4,6 V**, lấy nguồn module từ chân `5V` của bo như bảng trên.
   - Nếu được **0 V hoặc < 4,6 V**, đường 5 V của bo không cấp ra chân, hoặc bị sụt áp qua diode. Khi đó lấy 5 V cho `DC+` từ một nguồn 5 V riêng ≥ 1 A, và **nối GND của nguồn này với GND bo 2**.
3. Không bao giờ đưa 5 V hoặc 12 V vào chân `3V3` hay bất kỳ GPIO nào.

## 4. Tải DC thấp áp (ví dụ 12 V)

Mỗi kênh có 3 cọc: `NO` (thường hở), `COM` (chung), `NC` (thường đóng). Dùng `COM` + `NO` để tải tắt khi relay nhả hoặc khi mất liên lạc.

```text
Adapter 12 V (+) ──▶ COM (kênh n)
                    NO  (kênh n) ──▶ (+) tải
Adapter 12 V (−) ─────────────────▶ (−) tải
NC: để trống
```

- **Quạt, motor, van điện từ** là tải cảm: mắc **diode 1N4007** (hoặc 1N5819) song song ngược với tải. Đầu có vạch (cathode) nối (+) tải, đầu còn lại nối (−) tải. Diode chặn xung điện áp khi ngắt, giúp tiếp điểm bền và ESP32 không bị reset. Dải LED không cần diode này.
- (−) của adapter 12 V **không cần** nối với GND ESP32, vì tiếp điểm relay đã cách ly. Giữ dây 12 V tách xa hàng chân ESP32.
- Adapter 12 V phải đủ dòng cho tổng các tải bật cùng lúc. Nên lắp cầu chì (1–3 A tùy tải) ở dây (+) 12 V. Mỗi kênh giữ dưới vài ampe, vì cọc vít và đường mạch trên module nhỏ hơn định mức 10 A in trên relay.

## 5. Thứ tự thử

Lệnh PowerShell chạy ở thư mục IOT. Thay `COMx`, `COMy` bằng cổng thật. Dùng `& $DeskPio device list` để xem cổng (biến `$DeskPio` khai báo như ở [LAB.md mục 1](LAB.md#1-chuẩn-bị-và-cổng-usb)).

1. **Relay chưa nối tải.** Nạp bản test cho bo 2:
   ```powershell
   & $DeskPio run -d firmware -e s3_lab_relays -t upload --upload-port COMy
   ```
   ```powershell
   & $DeskPio device monitor --port COMy --baud 115200
   ```
   Gõ `1`…`4`: relay kênh đó hút 2 giây, LED kênh sáng, đồng hồ đo `COM–NO` thông. Gõ `0` để tắt hết. Gõ `m` và ghi lại **Wi-Fi STA MAC của bo 2**.
2. **Kiểm tra lúc khởi động.** Bấm `RST` trên bo 2 vài lần. Không kênh nào được hút lúc boot. Nếu relay hút khi lẽ ra phải nhả, hoặc ngược lại, kiểm tra lại jumper đang ở `H`.
3. **Ghép cặp.** Lấy MAC bo 1 từ dòng JSON `hello`/heartbeat khi nạp `yolo_uno`, hoặc gõ `m` khi chạy `yolo_lab_sensors`. Tạo `firmware/include/config.local.h` từ `config.example.h`, với `YOLO_PEER_MAC` = MAC bo 1 và `RELAY_PEER_MAC` = MAC bo 2. Sau đó nạp cả hai bo:
   ```powershell
   & $DeskPio run -d firmware -e yolo_uno -t upload --upload-port COMx
   ```
   ```powershell
   & $DeskPio run -d firmware -e s3_relay -t upload --upload-port COMy
   ```
4. Rút bo 2 khỏi laptop, cấp nguồn bằng sạc 5 V. Giữ bo 1 cắm laptop (cổng `USB`) và chạy gateway với COM của bo 1. Trên dashboard, bật/tắt từng kênh: mỗi lần phải có ACK, và đúng relay hút.
5. Rút USB bo 1 hoặc tắt gateway: cả 4 relay phải nhả trong khoảng 5 giây.
6. Chỉ sau khi các bước trên đều đạt mới nối tải 12 V theo mục 4, và thử lại bước 4–5 khi có tải.

Cập nhật 17/12/2026: đã nạp bản lab và bản chính trên hai S3 thật. Người dùng xác nhận bốn relay sáng/click rồi tắt ở test lab không tải. Hai bo đã online qua ESP-NOW trên gateway hardware; bốn lệnh OFF nhận ACK. Đã kiểm ON/OFF đủ bốn kênh qua dashboard (người dùng quan sát) và watchdog kênh 1 khi dừng gateway: OFF sau khoảng 4,97 giây; restart giữ OFF. Đã đo COM–NO đủ bốn kênh bằng đồng hồ không tải: ON thông, OFF hở. Còn kiểm nguồn/reset bo, rút USB bridge và thử tải theo bảng nghiệm thu.
