# Desk Buddy — Trợ lý bàn học IoT

Desk Buddy theo dõi nhiệt độ, độ ẩm và ánh sáng tại bàn học, phát hiện người ngồi bằng webcam
và bật/tắt đèn, quạt qua relay. Điều khiển được từ dashboard trên laptop hoặc từ CoreIOT.

Đồ án môn IoT (CO3037), Trường Đại học Bách khoa – ĐHQG-HCM.

| Thành viên | MSSV | Phụ trách chính |
| --- | --- | --- |
| Nguyễn Tam Long | 23526944 | Gateway, Serial, MQTT, tích hợp |
| Trần Ngọc Bảo | 2352109 | Firmware hai bo S3, cảm biến, relay, kiểm thử bo |
| Lê Nguyễn Gia Phúc | 2352931 | Dashboard, AI, CoreIOT, demo |

## Kiến trúc

```text
CoreIOT  <── MQTT TLS / RPC ──>  Laptop (gateway Python + SQLite + AI + dashboard)
                                        │ USB Serial
                                 Bo S3 cảm biến (desk-main): DHT22 + CdS
                                        │ ESP-NOW
                                 Bo S3 relay (relay-s3) ──> relay 4 kênh 5 V ──> đèn LED, quạt 12 V
```

- **Phần cứng:** hai bo YD-ESP32-S3, cảm biến DHT22 và CdS, module relay 4 kênh 5 V.
- **Gateway:** Python, chạy trên laptop. Lưu dữ liệu bằng SQLite, phục vụ dashboard VI/EN tại `127.0.0.1`.
- **AI:** nhận diện người bằng OpenCV (HOG + SVM, YuNet), chạy trên CPU laptop.
- **Cloud:** CoreIOT (ThingsBoard) qua Gateway API, có dashboard, RuleChain và cảnh báo.

Không cần mạch vẫn chạy được: chế độ **giả lập** tạo hai bo ảo và gắn nhãn `simulated: true`.

## Chạy nhanh (giả lập, không cần mạch)

Cần Python 3.10 trở lên (khuyến nghị 3.12). Repo riêng tư nên cần tài khoản có quyền để clone.

```powershell
git clone https://github.com/long89kev/desk-buddy-iot.git
cd desk-buddy-iot
python -m venv .venv
.\.venv\Scripts\python.exe -m gateway.server
```

Mở <http://127.0.0.1:8765>, dừng bằng Ctrl+C. Trên Windows có thể chạy nền bằng `.\start.ps1`
và dừng bằng `.\stop.ps1`. Hướng dẫn sử dụng đầy đủ nằm ở <http://127.0.0.1:8765/help>.

Những thứ nên thử trên dashboard:

1. Bật đèn bàn: lệnh ở trạng thái *pending* cho tới khi bo xác nhận (ACK).
2. Chọn kịch bản **Nóng lên** để tạo cảnh báo nhiệt độ.
3. Bật tự tắt rồi chọn **Rời bàn**; thử **Offline**.
4. Dùng Pomodoro, tải CSV và nhật ký sự kiện.

## Chạy với phần cứng thật

| Target PlatformIO | Bo | Vai trò |
| --- | --- | --- |
| `yolo_uno` | S3 cảm biến | Cầu nối USB ↔ ESP-NOW; DHT22 DATA ở GPIO11, CdS ở GPIO4 |
| `s3_relay` | S3 relay | Điều khiển relay qua GPIO4–7 (jumper H), tự tắt hết sau 5 s mất liên lạc |
| `yolo_uno_demo` | S3 cảm biến | Số đo tổng hợp, có nhãn `simulated` |
| `yolo_lab_sensors` | S3 cảm biến | Thử DHT22/CdS và in địa chỉ MAC |
| `s3_lab_relays` | S3 relay | Thử relay không tải qua Serial, xung 2 giây |

Các bước:

1. Sao chép `firmware/include/config.example.h` thành `firmware/include/config.local.h` và điền
   Wi-Fi STA MAC của hai bo. File này không được commit. MAC để mặc định 0 thì radio cố ý bị tắt.
2. Build: `.\firmware\build.ps1` (thêm `-Demo -Lab` để build cả các target thử). Cần PlatformIO Core.
3. Nạp `yolo_uno` cho bo cảm biến và `s3_relay` cho bo relay.
4. Chạy gateway ở chế độ phần cứng, thay `COM5` bằng cổng của bo cảm biến:

   ```powershell
   .\start.ps1 -Mode hardware -SerialPort COM5 -Port 8766
   ```

5. Kiểm tra số đo cảm biến: `.\.venv\Scripts\python.exe -m tools.verify_hardware --port 8766`.
   Thêm `--channels 1 2` để theo dõi thêm việc bật/tắt relay.

Lưu ý:

- Module relay dùng nguồn 5 V. Nguồn 12 V chỉ đi qua tiếp điểm COM–NO tới tải.
- Ở chế độ phần cứng, gateway không tự tạo số đo thay thế; bo offline thì không nhận lệnh.
- ACK chỉ xác nhận đã đổi GPIO. Muốn chắc tải đã chạy, cần đo tiếp điểm hoặc nhìn tải.
- Ánh sáng là phần trăm tương đối 0–100 %, **không phải lux**.

Tài liệu chi tiết:

- Đi dây và nguồn: [firmware/WIRING_S3_RELAY.md](firmware/WIRING_S3_RELAY.md)
- Quy trình thử trên lab: [firmware/LAB.md](firmware/LAB.md)
- Lắp và nạp trên Linux: [docs/ASSEMBLY-LINUX.md](docs/ASSEMBLY-LINUX.md)
- Đấu tải DC (LED, quạt): [docs/LOADS-DC.md](docs/LOADS-DC.md)
- Giao thức JSON Lines và MQTT/RPC: [docs/protocol.md](docs/protocol.md)

## AI nhận diện người

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt
.\.venv\Scripts\python.exe -m tools.prepare_ai_demo
```

Lệnh thứ hai cần mạng ở lần đầu để tải ảnh mẫu OpenCV (đã khóa SHA-256) và tạo video thử trong `data/`.
Sau đó chạy gateway và mở `/#ai`:

- **Video thử:** chọn `deskbuddy-demo.avi`, đặt ngưỡng vắng 5 giây. Video phát lại có nhãn *replay*
  và **không bao giờ điều khiển relay**.
- **Webcam:** chọn Webcam rồi bấm Bắt đầu AI. Camera chỉ mở khi bấm nút này.

Cách hệ thống xử lý kết quả:

- Mất hình hoặc mẫu quá cũ thì trạng thái là *unknown*, không tính là vắng người.
- Tự tắt thiết bị khi vắng người mặc định là **tắt**. Chỉ nên bật sau khi đã kiểm tra góc đặt camera.
- Model có thể bỏ sót hoặc nhận nhầm. Số vùng phát hiện không phải số người đã được xác minh.
- Hình webcam không được lưu vào SQLite hay gửi lên cloud. Chỉ các key `ai_*` được gửi đi.

## Kết nối CoreIOT

1. Trên CoreIOT, tạo thiết bị **DeskBuddy Gateway** và bật **Is gateway**.
2. Cài thư viện: `.\.venv\Scripts\python.exe -m pip install -r requirements-mqtt.txt`.
3. Trên dashboard local, nhập hostname, cổng (8883 với TLS) và access token, rồi kết nối.
4. Khi MQTT báo connected, kiểm tra hai thiết bị con `desk-main`, `relay-s3` trong Latest telemetry.
5. Import dashboard và RuleChain theo [coreiot/README.md](coreiot/README.md).

Lưu ý:

- Token chỉ giữ trong RAM. Khởi động lại gateway thì nhập lại. Không đưa token vào source hay commit.
- Lệnh RPC: thiết bị `relay-s3`, method `setRelay`, params `{"channel":1,"value":true}`.
  Lệnh chỉ được coi là thành công sau khi bo gửi ACK.
- PUBACK của MQTT chỉ cho biết broker đã nhận, không chứng minh CoreIOT đã lưu dữ liệu.
- Khi mất mạng, gateway vẫn lưu cục bộ nhưng chưa gửi bù lịch sử lên cloud.

## Kết quả nghiệm thu phần cứng (17/12/2026)

| Hạng mục | Kết quả |
| --- | --- |
| DHT22 | 12/12 mẫu hợp lệ trong 30 s (31,1–31,2 °C; 56,5–57,4 %RH) |
| CdS | Che 24–26 %, phòng 62–68 %, đèn chiếu 91–95 % |
| Relay qua USB + ESP-NOW | 4/4 kênh có ACK, trung bình 0,349 s; COM–NO thông mạch cả 4 kênh |
| Watchdog | Tắt hết relay sau 4,6–5,0 s khi gateway dừng; khởi động lại vẫn giữ OFF |
| CoreIOT | Dữ liệu thật trên cloud; RPC bật/tắt được LED (CH1) và quạt (CH2) |
| Cảnh báo nhiệt độ | Tạo và tự xóa cảnh báo, có thông báo Web (ngưỡng tạm 33/32 °C) |
| Cảnh báo vắng người | Webcam thật: CoreIOT tạo cảnh báo 22:40:01, tự xóa 22:40:13 |

Chưa thử: bật nguồn/reset bo relay, mất nguồn relay, mất sóng ESP-NOW, rút USB bo cầu nối,
độ chính xác của AI. Chi tiết và minh chứng:
[docs/hardware-acceptance.md](docs/hardware-acceptance.md),
[docs/PROGRESS-2026-12-17.md](docs/PROGRESS-2026-12-17.md) và thư mục `data/hardware-evidence/`.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-mqtt.txt -r requirements-hardware.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
Get-ChildItem tests\*.cjs | ForEach-Object { node $_.FullName }
.\.venv\Scripts\python.exe tests\firmware_host\run.py
```

- Dòng 2: unit test Python. Một test được bỏ qua nếu chưa chạy `tools.prepare_ai_demo`.
- Dòng 3: test dashboard, song ngữ VI/EN và gói CoreIOT. Cần Node.js, không cần `npm install`.
- Dòng 4: biên dịch driver DHT22/CdS và logic relay để chạy trên PC. Cần `g++` hoặc `clang++`.
- Build firmware bằng `.\firmware\build.ps1 -Demo -Lab`. Lệnh này không mở cổng COM và không nạp bo.

Không có test nào cần bo mạch hay token CoreIOT.

## Cấu trúc thư mục

```text
gateway/        Gateway: core, HTTP API, Serial, MQTT, AI, dashboard (static/)
firmware/       Firmware PlatformIO cho hai bo S3: 5 target, driver, cấu hình mẫu
coreiot/        Script sinh và file JSON import dashboard, RuleChain
tests/          Test Python, JavaScript và C++ chạy trên PC
tools/          Chuẩn bị video AI, kiểm tra phần cứng và CoreIOT trên hệ thống đang chạy
docs/           Giao thức, lắp ráp, đấu tải, nghiệm thu
report/         Nguồn LaTeX của báo cáo
data/           Dữ liệu chạy (gitignore), trừ data/hardware-evidence/
```

`.venv/`, log, bản build và `config.local.h` không được commit.

## Nguồn tham khảo và việc dùng AI

AI được dùng hỗ trợ lập trình, kiểm thử và viết tài liệu. Mỗi thành viên tự review, chạy thử
và chịu trách nhiệm giải thích phần mình làm. Commit ghi đúng người thực hiện.

- OpenCV HOG/SVM có sẵn trong thư viện. Ảnh mẫu OpenCV 4.12.0 có nguồn và SHA-256 trong `tools/prepare_ai_demo.py`.
- YuNet 2023mar: `gateway/models/`, giấy phép `YuNet.LICENSE`.
- Three.js: `gateway/static/vendor/three/LICENSE`.
- Mẫu ThingsBoard: nguồn ghi trong `coreiot/README.md` và `coreiot/references/`.
- Template báo cáo HCMUT của cộng đồng: `report/README.md`, `report/TEMPLATE-LICENSE`.
