# Test lab: hai ESP32-S3, DHT22 + CdS

Cập nhật 17/12/2026: DHT22 thay DHT20, dùng một chân DATA GPIO11; không còn SDA/SCL.
Hướng dẫn từng bước trên Linux: [ASSEMBLY-LINUX.md](../docs/ASSEMBLY-LINUX.md).

## 1. Chuẩn bị và cổng USB

Hai bo YD-ESP32-S3; dùng cổng USB native (nhãn USB) cho Serial CDC.
Lệnh chạy từ thư mục gốc của repo. Rút nguồn khi đổi dây.
Trên Linux dùng `pio device list`, chọn đường dẫn `/dev/serial/by-id/...` nếu có;
trên Windows thay bằng COM thực tế. Đóng monitor/gateway trước khi upload.

## 2. Test riêng DHT22 và module quang trở

| Cảm biến | Chân cảm biến → chân ESP32-S3 cảm biến |
| --- | --- |
| DHT22 module 3 chân | `+ / VCC → 3V3`, `DATA / OUT / S → GPIO11`, `− / GND → GND`. Đọc nhãn trên module; thứ tự chân tùy module. |
| DHT22 rời 4 chân | Nhìn mặt lưới, chân hướng xuống: 1 VCC → 3V3, 2 DATA → GPIO11, 3 NC bỏ trống, 4 GND → GND; đối chiếu datasheet linh kiện. Thêm 10 kΩ giữa DATA và 3V3. |
| Module CdS LM393 | `VCC → 3V3`, `GND → GND`, `AO → GPIO4`, `DO` bỏ trống. |

Module DHT22 thường có sẵn điện trở pull-up; nếu thiếu, thêm **10 kΩ giữa DATA và 3V3**.
GPIO12 để trống. Không dùng lại dây SDA/SCL cũ. Không cấp 5 V cho module cảm biến:
DATA/AO phải nằm trong mức 3,3 V của ESP32.

Ví dụ Linux, sau khi đặt đúng cổng:

```bash
pio device list
SENSOR_PORT='/dev/serial/by-id/THAY_BANG_CONG_BO_CAM_BIEN'
pio run -d firmware -e yolo_lab_sensors -t upload --upload-port "$SENSOR_PORT"
pio device monitor --port "$SENSOR_PORT" --baud 115200
```

| Thao tác | Kết quả cần thấy |
| --- | --- |
| Cắm riêng DHT22 | Sau khởi động khoảng 2 giây, `DHT22: ... C, ... %RH`, tiếp theo mỗi 2,5 giây. |
| Gõ `w` | In hướng dẫn DATA/VCC/GND và chân CdS. DHT22 không có địa chỉ I²C. |
| Tháo DATA khi đã ngắt nguồn, rồi bật lại | `DHT22: read failed ...`; không tạo nhiệt độ/độ ẩm thay thế. |
| Che/rọi CdS | `% bright` giảm/tăng. Nếu ngược chiều, thêm `-D DESK_LIGHT_BRIGHT_IS_LOW=0` vào flags `env:yolo_uno`. |
| Gõ `m` | In Wi-Fi STA MAC của bo cảm biến để đối chiếu ghép cặp. |

Chưa gắn CdS thì bỏ qua số Light: AO hở vẫn có thể cho số vô nghĩa.
Có thể tắt input này bằng `-D DESK_LIGHT_PIN=-1` trong flags `env:yolo_uno`.
Muốn đổi DHT DATA, dùng `-D DESK_DHT_PIN=<GPIO phù hợp>`; không trùng CdS hay chân USB/flash.

Lỗi đọc DHT22: kiểm tra đúng chân theo nhãn, GND chung, pull-up lên 3V3, dây ngắn,
nguồn ổn định. Firmware đã giới hạn nhịp đọc; không thay bằng vòng đọc liên tục.
`light` là mức sáng tương đối 0–100 %, không phải lux. ADC1 GPIO1–10 được dùng cho CdS.

## 3. Relay S3 và ghép cặp

Theo [WIRING_S3_RELAY.md](WIRING_S3_RELAY.md): kiểm đúng module relay 5 V/jumper H,
test không tải, lấy MAC và đối chiếu `include/config.local.h` hiện có, rồi nạp
`yolo_uno` và `s3_relay`. Không ghi đè MAC local bằng cấu hình mẫu toàn số 0.

## 4. Nghiệm thu toàn hệ thống

Hoàn thành [hardware-acceptance.md](../docs/hardware-acceptance.md), ghi ngày/người thử
và minh chứng. ACK xác nhận GPIO; cần kiểm tiếp điểm và tải riêng.

Nguồn đấu DHT22: [Adafruit](https://learn.adafruit.com/dht/connecting-to-a-dhtxx-sensor),
[thư viện 1.4.6](https://github.com/adafruit/DHT-sensor-library/tree/1.4.6).
