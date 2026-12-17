# Lắp Desk Buddy trên Linux — DHT22, 17/12/2026

Cấu hình: hai YD-ESP32-S3, DHT22 module 3 chân, CdS LM393, relay 4 kênh 5 V có H/L.
Đánh dấu bo 1 = cảm biến, bo 2 = relay. Lắp và kiểm từng tầng dưới đây.
Rút mọi nguồn trước khi thay dây. Chưa đấu tải vào COM/NO/NC trong các bước 1–4.

## 1. Bo 1: thử riêng DHT22

Đọc nhãn chân trên module; thứ tự trái/phải không cố định.

| DHT22 | Bo 1 ESP32-S3 |
| --- | --- |
| `+` hoặc `VCC` | `3V3` |
| `DATA`, `OUT` hoặc `S` | `GPIO11` (chân in `11`, không phải chân thứ 11) |
| `−` hoặc `GND` | `GND` |

GPIO12 bỏ trống. Module thường có sẵn pull-up; nếu thiếu, mắc 10 kΩ từ DATA lên 3V3.
Cắm dây USB **có dữ liệu** từ laptop vào cổng **USB native** của bo 1, không phải cổng COM.

```bash
cd desk-buddy-iot
pio device list
ls -l /dev/serial/by-id/
```

Chỉ cắm một bo khi xác định cổng. Lấy đúng đường dẫn vừa xuất hiện:

```bash
SENSOR_PORT='/dev/serial/by-id/THAY_BANG_CONG_BO_1'
pio run -d firmware -e yolo_lab_sensors -t upload --upload-port "$SENSOR_PORT"
pio device monitor --port "$SENSOR_PORT" --baud 115200
```

Đợi khoảng 2 giây. Cần thấy `DHT22: 27.xx C, 6x.xx %RH` (ví dụ, không phải số bắt buộc),
cập nhật mỗi 2,5 giây. Chưa nối CdS: bỏ qua phần Light. Gõ `m` lấy MAC bo 1, `w` xem dây.
Ctrl+C đóng monitor. Nếu không thấy dòng khởi động, gõ `w`/`m` sau khi mở monitor.
Nếu số liệu không hợp lý hoặc `read failed`, kiểm tra nguồn/nhãn dây/pull-up trước khi đi tiếp.

Không có cổng: thử dây dữ liệu khác, cổng USB khác; kiểm tra `pio device list` và `lsusb`.
Nếu upload không bắt được bo, giữ BOOT, nhấn/thả RST, thả BOOT rồi liệt kê lại cổng.
Sau upload, có thể cần RST và chọn lại cổng ứng dụng.
Lỗi permission: xem nhóm thiết bị bằng `ls -l /dev/ttyACM* /dev/ttyUSB*` và nhóm user bằng `id`.
Trên distro dùng `dialout`, thêm user bằng `sudo usermod -aG dialout "$USER"`, rồi đăng xuất/đăng nhập.

## 2. Bo 1: thêm CdS

Rút USB. Nối VCC CdS → 3V3, GND → GND, AO → GPIO4; DO để trống. Cắm lại USB,
mở lại monitor cùng lệnh trên. Che/rọi cảm biến: `% bright` phải giảm/tăng.
Chiều ngược thì đổi `DESK_LIGHT_BRIGHT_IS_LOW` theo [LAB.md](../firmware/LAB.md).
Ghi ít nhất 10 mẫu nhiệt độ/độ ẩm, kèm điều kiện sáng/tối và timestamp.

## 3. Bo 2: relay không tải

Đối chiếu đúng module 5 V có jumper H/L trước khi cấp nguồn.
Đặt các jumper ở **H**. Nối theo nhãn:

| Bo 2 | Module relay |
| --- | --- |
| GND | GND / DC− |
| GPIO4 | IN1 |
| GPIO5 | IN2 |
| GPIO6 | IN3 |
| GPIO7 | IN4 |

Relay cần nguồn 5 V đủ dòng; không cấp từ 3V3. Khi dùng nguồn 5 V riêng cho module:
`+5 V → VCC/DC+`, `− → GND/DC−`, và nối GND nguồn với GND bo 2.
Giữ dây +5 V ngoài bo khi bo đang cắm USB laptop để tránh cấp ngược hai nguồn.
Nếu dùng chân 5V bo 2, chỉ làm sau khi đo nguồn đúng theo
[WIRING_S3_RELAY.md](../firmware/WIRING_S3_RELAY.md#3-nguồn).

Cắm riêng bo 2, xác định cổng, rồi:

```bash
RELAY_PORT='/dev/serial/by-id/THAY_BANG_CONG_BO_2'
pio run -d firmware -e s3_lab_relays -t upload --upload-port "$RELAY_PORT"
pio device monitor --port "$RELAY_PORT" --baud 115200
```

Gõ `1`–`4`: đúng kênh hút 2 giây; `0` tắt hết; `m` in MAC bo 2.
Reset bo vài lần: relay phải OFF khi boot. Kiểm COM–NO bằng đồng hồ khi không có tải/nguồn tải.
Nếu không hút với mức HIGH 3,3 V hoặc hút khi reset, dừng để kiểm đúng loại module và cực tính;
không đưa 5 V vào GPIO. Ctrl+C trước khi nạp tiếp.

## 4. Ghép hai bo và gateway

File `firmware/include/config.local.h` local đã có MAC. Đối chiếu với MAC vừa đọc;
không copy đè từ example. `YOLO_PEER_MAC` là MAC bo 1; `RELAY_PEER_MAC` là MAC bo 2.
Hai bo cùng `RADIO_CHANNEL=1`. Trong hai terminal/lần cắm, đặt đúng biến cổng rồi nạp:

```bash
pio run -d firmware -e yolo_uno -t upload --upload-port "$SENSOR_PORT"
pio run -d firmware -e s3_relay -t upload --upload-port "$RELAY_PORT"
```

Bo 1 giữ USB với laptop; bo 2 có thể chạy bằng sạc USB 5 V đủ dòng. Đóng mọi Serial Monitor.
Dùng Python đã cài pyserial (`requirements-hardware.txt`), ví dụ môi trường riêng:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-hardware.txt
.venv/bin/python -m gateway.server --mode hardware --serial-port "$SENSOR_PORT" --port 8766
```

Nếu đã có `.venv` thì dùng lại, bỏ lệnh tạo. Mở http://127.0.0.1:8766.
Cả `desk-main` và `relay-s3` phải online; nhiệt độ/độ ẩm thay đổi từ cảm biến thật.
Bật/tắt từng relay: pending → ACK, đúng relay vật lý, sau mỗi ca trả OFF.
Bật một kênh không tải rồi Ctrl+C dừng gateway hoặc rút USB bo 1:
relay phải nhả sau khoảng 5 giây. Kiểm tiếp điểm, không chỉ LED.
Khởi động lại: lệnh cũ không được tự phát lại. Ghi kết quả H01–H08 vào bảng nghiệm thu.

## 5. Tải DC và CoreIOT

Sau khi các thử nghiệm không tải đạt, rút tất cả nguồn. Dùng tải DC thấp áp phù hợp:
`nguồn tải (+) → COM`, `NO → tải (+)`, `tải (−) → nguồn tải (−)`; NC bỏ trống.
Nguồn tải không cấp vào VCC relay/GPIO. Quạt/motor DC cần diode bảo vệ phù hợp mắc song song
ngược tải (cathode có vạch về +). Xem hướng dẫn nguồn/tải chi tiết trước khi nối.
Chỉ dùng tải DC thấp áp cho quy trình này; không đấu điện lưới.

Thử lại từng kênh và watchdog khi có tải. Sau đó cấu hình MQTT trên dashboard, kiểm
Latest telemetry/RPC của `relay-s3`, alarm tạo/clear, Web notification và webcam.
Dùng [hardware-acceptance.md](hardware-acceptance.md) để giữ log/ảnh/người thử.

Các file PDF/KiCad và binary releases trong snapshot cũ chưa phản ánh DHT22;
nguồn firmware hiện tại cùng hướng dẫn này là cấu hình lắp mới.
Nguồn DHT22: [Adafruit wiring](https://learn.adafruit.com/dht/connecting-to-a-dhtxx-sensor).


## Trạng thái lắp thực tế ngày 17/12/2026

Hai bo đã nạp firmware chính và online trên gateway http://127.0.0.1:8766.
Bo cảm biến nối qua by-id `usb-Espressif_USB_JTAG_serial_debug_unit_7C:E8:B1:B2:6C:CC-if00`;
bo relay MAC `14:63:93:24:28:80`, cùng channel 1. Các lệnh OFF qua gateway đều có ACK.
Giữ module relay và S3 relay có nguồn; giữ nguyên dây GPIO4–7 và GND, chưa nối tải.
Trên dashboard: thử Bật kênh 1 → chờ ACK và quan sát relay → Tắt → chờ ACK.
Firmware chính giữ ON tới lệnh OFF hoặc watchdog mất liên lạc; không phải xung lab 2 giây.
Các phép thử còn lại phải ghi kết quả thật vào bảng nghiệm thu.

Chạy lại gateway sau khi dừng (đóng mọi Serial Monitor trước):

```bash
cd desk-buddy-iot
python3 -m gateway.server --mode hardware --serial-port '/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_7C:E8:B1:B2:6C:CC-if00' --port 8766
```

Nếu gateway hiện đang chạy thì dùng phiên đó, không chạy thêm vào cùng cổng.


Watchdog đã thử thực tế kênh 1 ngày 17/12: bật có ACK, dừng riêng phần mềm gateway
trong khi hai bo/module còn nguồn; bo relay tự báo OFF sau khoảng 4,97 giây và người
dùng xác nhận nhả. Restart gateway tự nối lại hai bo, relay giữ OFF. Ca rút USB bridge,
đo tiếp điểm và tải còn phải thử riêng. Không ngắt nguồn bo relay để thay phép thử
watchdog vì khi mất nguồn relay vốn sẽ nhả.
