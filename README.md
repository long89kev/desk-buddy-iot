# Desk Buddy - IoT Workspace

Gateway Python, dashboard VI/EN, AI nhận diện người và firmware cho **hai ESP32-S3**.
Bo cảm biến đọc DHT22 + CdS, nối USB với laptop và ESP-NOW với bo điều khiển module relay 4 kênh 5 V.
Không sử dụng bo ESP32-C3. Chế độ giả lập chạy được khi chưa cắm mạch.

Nghiệm thu phần cứng ngày 17/12/2026 (DHT22, relay có tải, watchdog, CoreIOT): [docs/hardware-acceptance.md](docs/hardware-acceptance.md), [docs/PROGRESS-2026-12-17.md](docs/PROGRESS-2026-12-17.md). Lắp và nạp trên Linux: [docs/ASSEMBLY-LINUX.md](docs/ASSEMBLY-LINUX.md); tải DC: [docs/LOADS-DC.md](docs/LOADS-DC.md); minh chứng: `data/hardware-evidence/`.

```text
CoreIOT <--MQTT/RPC--> Laptop: Python + SQLite + AI + Dashboard
                          |
                      USB Serial
                          |
                 S3 cảm biến (desk-main)
                          |
                       ESP-NOW
                          |
                 S3 relay (relay-s3) --> module relay 5 V --> tải DC
```

Repo: [long89kev/desk-buddy-iot](https://github.com/long89kev/desk-buddy-iot).

| Thành viên | MSSV | Phần chính |
| --- | --- | --- |
| Nguyễn Tam Long | 23526944 | Gateway, Serial, MQTT, tích hợp |
| Trần Ngọc Bảo | 2352109 | Firmware hai S3, cảm biến, relay và kiểm thử bo |
| Lê Nguyễn Gia Phúc | 2352931 | Dashboard, AI, CoreIOT và demo |

## Chạy bản clone sạch, không cần mạch

Python 3.10+; khuyến nghị Python 3.12 như CI. Giả lập chỉ dùng thư viện chuẩn.
Repo riêng tư cần tài khoản được cấp quyền để clone.

```powershell
git clone https://github.com/long89kev/desk-buddy-iot.git
cd desk-buddy-iot
python -m venv .venv
.\.venv\Scripts\python.exe -m gateway.server
```

Mở **http://127.0.0.1:8765**. Dừng bằng Ctrl+C.
Windows có thể chạy nền bằng `./start.ps1`, dừng bằng `./stop.ps1`.
Nếu PowerShell chặn script, dùng lệnh Python trực tiếp.

Thử bật đèn bàn → pending → ACK; chọn Nóng lên để tạo cảnh báo;
bật tự tắt và chọn Rời bàn; thử offline; Pomodoro; tải CSV và nhật ký sự kiện.
Các board giả có `simulated: true`.

## Kiểm tra trước khi push

Node.js cần cho kiểm tra dashboard và gói cloud, không cần `npm install`.
MQTT/Serial là thư viện tùy chọn khi giả lập; cài để chạy đủ bài kiểm thử kết nối local.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-mqtt.txt -r requirements-hardware.txt
.\.venv\Scripts\python.exe -m tools.check_project
```

Lệnh này chạy unit test Python, cú pháp JS, test dashboard/VI-EN/CoreIOT và test C++ host nếu có compiler.
Kết quả: `output/checks/latest.json` và log từng bước; thiếu compiler ghi `skipped`.
CI chạy khi push/PR trên Linux/Windows, cùng job AI và build firmware riêng.

Kiểm tra đầy đủ AI và build S3, cần PlatformIO Core và g++/clang++:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt
.\.venv\Scripts\python.exe -m tools.prepare_ai_demo
.\.venv\Scripts\python.exe -m tools.check_project --with-ai --firmware --require-host
```

Lần đầu chuẩn bị AI cần mạng để lấy ảnh mẫu OpenCV đã khóa SHA-256.
Video sinh dưới `data/`, không nằm trong Git. Build không mở COM hoặc nạp bo.
Kết quả kiểm chứng: [test-results.md](docs/test-results.md).

## AI tại gateway

Cài AI và chuẩn bị video như trên, chạy gateway rồi mở `/#ai`.
Chọn Video thử → `deskbuddy-demo.avi`; đặt ngưỡng 5 giây để thử đoạn trống.
Video ghép từ ảnh mẫu/khung đen có nhãn phát lại và **không điều khiển relay**.

Webcam chỉ mở khi chọn Webcam và bấm Bắt đầu AI. HOG/SVM phát hiện người;
YuNet bổ sung tìm mặt với webcam. Auto-off mặc định tắt; chỉ bật sau khi đánh giá góc đặt camera.
Mất hình/mẫu cũ → unknown, không tính là vắng người. Model có thể bỏ sót/nhận nhầm;
số vùng phát hiện không phải số người đã xác minh. Hình webcam không lưu trong SQLite/cloud.
Kết quả gửi bằng key `ai_*` của DeskBuddy Gateway. Đây là AI trên CPU laptop, không phải TinyML trên ESP32.

## CoreIOT

1. Tạo **DeskBuddy Gateway**, bật **Is gateway** trong instance CoreIOT của lab.
2. Cài `requirements-mqtt.txt`; nhập hostname, cổng, TLS và token vào form dashboard local.
3. Đợi MQTT connected; kiểm tra child `desk-main`, `relay-s3` và Latest telemetry.
4. Import dashboard/RuleChain theo [coreiot/README.md](coreiot/README.md).

Dùng thông số broker được lab cấp; giá trị mặc định trên form có thể cần đổi.
Token giữ trong RAM, restart phải nhập lại. Không đưa token vào source/commit.
RPC: `relay-s3` / `setRelay`, params `{"channel":1,"value":true}`; thành công sau ACK thiết bị.
PUBACK MQTT không thay việc kiểm tra dữ liệu lưu trên CoreIOT.

**Đổi ID ngày 09/12:** toàn bộ code/gói import mới dùng `relay-s3`.
Cần import lại dashboard và kiểm tra realtime/RPC với ID này;
kết quả lịch sử ở ID cũ không thay nghiệm thu bản mới.
Gateway lưu local khi mất mạng; chưa có phát lại toàn bộ lịch sử offline lên cloud.

## Firmware và phần cứng

| Target | Vai trò |
| --- | --- |
| `yolo_uno` | S3 cảm biến/bridge: USB CDC, DHT22 DATA GPIO11, CdS ADC GPIO4 |
| `s3_relay` | S3 điều khiển module relay 5 V, jumper H, GPIO4/5/6/7 |
| `yolo_uno_demo` | Số đo tổng hợp có nhãn simulated |
| `yolo_lab_sensors` | Test DHT22/CdS và lấy MAC |
| `s3_lab_relays` | Test relay không tải qua Serial, xung 2 giây |

Hai bo đều là YD-ESP32-S3; `yolo_uno` là tên target build của bo cảm biến.
Ánh sáng tương đối 0–100 %, **không phải lux**.

```powershell
.\firmware\build.ps1 -Demo -Lab
# Khi có bo: điền Wi-Fi STA MAC vào config.local.h và nạp đúng target.
.\start.ps1 -Mode hardware -SerialPort COM5 -Port 8766
```

Đi dây/nguồn: [WIRING_S3_RELAY.md](firmware/WIRING_S3_RELAY.md).
Quy trình lab: [LAB.md](firmware/LAB.md).
Ca nghiệm thu: [hardware-acceptance.md](docs/hardware-acceptance.md).
Hardware mode không tạo số đo thay thế; node offline không nhận lệnh.
ACK xác nhận GPIO; cần đo tiếp điểm/tải riêng. Chưa nghiệm thu đường vật lý khi chưa có bo.
MAC mặc định 0 cố ý tắt radio. Module relay nhận 5 V; 12 V chỉ qua tiếp điểm tới tải DC.

## Cấu trúc

```text
gateway/               Core, HTTP API, Serial/MQTT, AI và dashboard
firmware/              5 target S3, driver và cấu hình mẫu
coreiot/               Script và JSON dashboard/RuleChain
tests/                 Python, JavaScript, C++ host
tools/check_project.py Bộ kiểm tra trước khi push
docs/protocol.md       Giao thức JSON Lines, MQTT/RPC
report/                Nguồn LaTeX báo cáo
.github/workflows/     CI không cần bo/token
```

`data/`, `.venv/`, log, output, bản build và MAC local được gitignore.
Bản vẽ phần cứng cũ trong workspace không đưa vào repo mới; dùng hướng dẫn hai S3 hiện hành.
Báo cáo còn là nháp: kiểm mẫu thầy, mã nhóm, link video, số đo và đóng góp thực tế trước khi nộp.

## Nguồn và AI hỗ trợ

AI hỗ trợ lập trình, kiểm tra và tài liệu; từng thành viên phải review, thử và giải thích phần mình.
Các PR từ nay ghi đúng người làm; không đổi author để tạo lịch sử đóng góp giả.

- OpenCV HOG/SVM có sẵn; ảnh mẫu OpenCV 4.12.0 có nguồn/SHA-256 trong `tools/prepare_ai_demo.py`.
- YuNet 2023mar: `gateway/models/` và `YuNet.LICENSE`.
- Three.js: `gateway/static/vendor/three/LICENSE`.
- Mẫu ThingsBoard: nguồn tại `coreiot/README.md` và `coreiot/references/`.
- Template HCMUT cộng đồng: nguồn và giấy phép tại `report/README.md`, `report/TEMPLATE-LICENSE`.

Không tự nhận nghiệm thu phần cứng hoặc điểm môn học chỉ từ kết quả build/giả lập.
