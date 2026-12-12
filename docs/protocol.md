# Giao thức Desk Buddy v1

Hai ID ổn định: `desk-main` và `relay-s3`. API và bảng dữ liệu dùng trạng thái **đã báo về từ thiết bị**; pending command chỉ thành công sau ACK đúng ID. Mode `simulation` dùng thiết bị giả; mode `hardware` dùng USB Serial, không chạy simulator hoặc tự ACK. Chưa có endpoint HTTP cho bên ngoài đẩy ACK.

## Local HTTP API

| Method | Đường dẫn | Chức năng |
| --- | --- | --- |
| GET | `/api/health` | Nhận diện ứng dụng và chế độ |
| GET | `/api/state` | Trạng thái, lịch sử gần nhất, lệnh, Pomodoro, cloud |
| POST | `/api/commands` | Tạo lệnh relay, trả HTTP 202 |
| GET | `/api/commands/{id}` | Theo dõi trạng thái lệnh |
| POST | `/api/simulation` | Kịch bản, bật/tắt giả lập một thiết bị, quy tắc vắng mặt |
| POST | `/api/pomodoro` | Start, pause, reset |
| POST | `/api/cloud/connect` | Cấu hình MQTT trong bộ nhớ, trả 202; chưa xác nhận broker đã kết nối |
| POST | `/api/cloud/disconnect` | Ngắt MQTT và bỏ cấu hình trong bộ nhớ |
| GET | `/api/export/csv` | Tải telemetry lưu local |
| GET | `/api/export/mqtt` | Payload mẫu Gateway API theo trạng thái hiện tại |

Mọi POST dùng JSON object và `Content-Type: application/json`. Giới hạn body 64 KiB. Lỗi validation trả 400; device offline hoặc kênh đang có lệnh trả 409. Các truy cập local bị giới hạn Host loopback; POST từ Origin khác bị từ chối.

### Cấu hình cloud

`/api/cloud/connect` nhận object có đúng `host` (hostname), `port` (integer), `tls` (boolean) và `token` (string). Không ghi cấu hình token xuống đĩa. Response chỉ có `ok: true`; theo dõi `cloud.status` ở `/api/state` để biết broker đã chấp nhận kết nối hay chưa. Cấu hình sai kiểu bị từ chối trước khi ngắt kết nối cũ. `/api/cloud/disconnect` nhận `{}`.

### Tạo lệnh

```json
{
  "device": "relay-s3",
  "method": "setRelay",
  "params": {"channel": 1, "value": true},
  "request_id": "client-generated-unique-id"
}
```

`channel` là integer 1–4, không phải boolean. `value` là boolean, không chấp nhận chuỗi `"false"`. `request_id` tùy chọn; gửi lại cùng ID và nội dung sẽ trả lại lệnh cũ. Dùng lại ID cho nội dung khác trả 409. Khả năng dedupe chỉ kéo dài khi bản ghi còn được giữ trong cơ sở dữ liệu.

Luồng: `pending` → `acknowledged` hoặc `timed_out`. Simulator ACK sau ít nhất 650 ms; timeout sau 8 giây. Khi tiến trình chạy bình thường, worker tick mỗi 200 ms; dashboard polling mỗi giây. UI không thay trạng thái relay tại thời điểm bấm nút.

### Giả lập

```json
{"scenario":"hot"}
```

Kịch bản: `normal`, `hot`, `away`.

```json
{"device":"relay-s3","enabled":false}
```

```json
{"auto_off":true}
```

Rule vắng mặt chỉ chạy khi dữ liệu cảm biến đang online và báo không có người liên tục ít nhất 10 giây. Không dùng mất kết nối cảm biến như bằng chứng rời bàn.

### Pomodoro

```json
{"action":"start","minutes":25}
```

Action: `start`, `pause`, `reset`. `minutes` là integer 1–120. Tiếp tục một timer đang pause giữ nguyên thời gian còn lại; reset dùng thời lượng đã chọn.

## MQTT cloud

Xem nguồn giao thức tại README. Kết nối MQTT 3.1.1; username là gateway access token, không phải token của từng child. Topic:

| Topic | Chiều | Ý nghĩa |
| --- | --- | --- |
| `v1/gateway/connect` | publish | `{"device":"relay-s3"}` |
| `v1/gateway/disconnect` | publish | Child offline |
| `v1/gateway/attributes` | publish | Thuộc tính `simulated` theo node |
| `v1/gateway/telemetry` | publish | Dữ liệu theo từng child |
| `v1/devices/me/telemetry` | publish | Heartbeat riêng của gateway, ngay khi kết nối và mỗi 10 giây |
| `v1/gateway/rpc` | subscribe/publish | Lệnh từ cloud / phản hồi |

Heartbeat của gateway gồm `ts` (mili giây) và `values` với `gateway_online`, `connected_devices`, `uptime_s`, `simulated`. Heartbeat tiếp tục chạy cả khi không có child nào online. Nó là dữ liệu thật về hoạt động tiến trình đang chạy ở chế độ giả lập, không sửa trực tiếp thuộc tính trạng thái server-side.

Cloud snapshot có `gateway_last_publish` (xếp gửi), `last_gateway_ack` (PUBACK của heartbeat), `last_telemetry_ack` (PUBACK telemetry child), `last_broker_ack` (PUBACK gần nhất), `ack_count`. Khi kết nối lại, các chỉ số ACK được khởi tạo lại. Token không có trong snapshot.

Telemetry minh họa:

```json
{
  "desk-main":[{"ts":1800000000000,"values":{"temperature":27.2,"humidity":62.1,"light":62,"presence":true,"simulated":true}}],
  "relay-s3":[{"ts":1800000000000,"values":{"relay_1":false,"relay_2":false,"relay_3":false,"relay_4":false,"simulated":true}}]
}
```

RPC request từ cloud:

```json
{"device":"relay-s3","data":{"id":1,"method":"setRelay","params":{"channel":1,"value":true}}}
```

Phản hồi sau ACK:

```json
{"device":"relay-s3","id":1,"data":{"success":true,"channel":1,"value":true}}
```

Timeout hoặc lỗi trả `success:false` và `error`. Không dùng phản hồi kiểu “đã nhận yêu cầu” để báo thiết bị đã bật. QoS 1 có thể giao trùng; adapter dùng device/RPC ID làm request key, phản hồi cũ cho cùng ID/nội dung.

## USB Serial và ESP-NOW — đã triển khai

Nguồn: `gateway/serial_transport.py`, `firmware/src/main.cpp`. Xem quy trình build/ghép cặp ở `firmware/README.md`.

USB 115200 baud, JSON Lines UTF-8, kết thúc bằng LF; CRLF được chấp nhận. Khung nhận tối đa 512 byte trước LF. Khung phát gateway gồm LF tối đa 512 byte. Firmware giới hạn payload ESP-NOW 240 byte, chỉ unicast giữa hai MAC cấu hình trước. Log boot, JSON sai, kiểu sai hoặc dòng quá dài bị bỏ; decoder đồng bộ lại ở LF tiếp theo. Không mở cổng COM ngoài tên đã chỉ định.

Gateway → Yolo, ping mỗi giây:

```json
{"v":1,"type":"ping","device":"desk-main"}
```

Yolo đổi device thành `relay-s3` và chuyển ping qua ESP-NOW. Lệnh giữ nguyên ID đến S3 relay:

```json
{"v":1,"type":"command","id":"uuid","device":"relay-s3","method":"setRelay","params":{"channel":1,"value":true}}
{"v":1,"type":"ack","id":"uuid","device":"relay-s3","ok":true,"simulated":false,"state":{"1":true,"2":false,"3":false,"4":false}}
```

`id` là chuỗi 1–36 ký tự, gateway sinh UUID. `params.channel` phải là integer 1–4, không nhận boolean; `value` và `ok` là boolean. ACK và mọi frame của relay-s3 phải có đủ bốn key `state` là `"1"` đến `"4"`, giá trị boolean. `relay_1` là tên telemetry MQTT, không phải key của object state trên USB.

Gateway chỉ xác nhận lệnh còn pending, đúng device/ID, tuổi nhỏ hơn 8 giây; ACK `ok:true` phải báo state kênh tương ứng trùng giá trị yêu cầu. `ok:false` kết thúc với `failed`; ACK không khớp state bị bỏ và chờ timeout. ACK không biết ID, đã hoàn thành hoặc đến muộn bị bỏ. USB write/ESP-NOW enqueue/heartbeat không phải ACK lệnh.

Heartbeat mỗi giây:

```json
{"v":1,"type":"heartbeat","device":"desk-main","simulated":false,"mac":"24:6F:28:11:22:33","radio_ready":true}
{"v":1,"type":"heartbeat","device":"relay-s3","simulated":false,"mac":"24:6F:28:44:55:66","state":{"1":false,"2":false,"3":false,"4":false}}
```

`hello` có cùng version/device, thêm MAC và radio_ready khi boot; S3 relay hello in trên USB riêng, không phải USB Yolo. Gateway không yêu cầu bắt được hello mới nhận heartbeat. `radio_ready` chỉ mô tả khởi tạo radio, không xác nhận peer đã kết nối.

Telemetry cảm biến thật (DHT20 cho nhiệt độ/độ ẩm, module quang trở CdS cho ánh sáng):

```json
{"v":1,"type":"telemetry","device":"desk-main","simulated":false,"values":{"temperature":27.2,"humidity":60.1,"light":60,"presence":true}}
```

Object values không rỗng, chỉ nhận các key trong ví dụ; được gửi một phần. Ba đại lượng đo phải là số hữu hạn, presence là boolean. `light` là mức sáng tương đối 0–100 % (0 = tối, 100 = sáng) đọc từ điện áp AO của quang trở, **không phải lux**; ngoài khoảng 0–100 bị từ chối. Mỗi key hết hạn độc lập sau 6 giây; bản ghi lịch sử chỉ lưu các key thật sự có trong frame đó. Bản Yolo mặc định không sinh telemetry; bản demo gửi giá trị tổng hợp với `simulated:true` và giữ nhãn demo trong heartbeat. CSV và MQTT giữ cờ này theo nguồn.

Khi Serial đứt, gateway đánh offline cả hai node và xóa giá trị cảm biến hiện thời. Thử mở lại đúng cổng sau 2 giây. Không phát lại lệnh từ phiên Serial cũ. Mỗi lệnh chỉ gửi một lần trong phiên; mất ACK có thể dẫn tới timeout dù GPIO đã đổi. Báo cáo GPIO trong heartbeat sau đó vẫn có thể cập nhật reported state, không biến timeout thành success.

S3 relay tắt bốn relay sau 5 giây không có ping/lệnh từ Yolo. Gateway đánh offline sau 6 giây không có frame. S3 relay chống lệnh trùng bằng cache 16 ID trong RAM, không bảo đảm qua reset/mất điện. ACK xác nhận trạng thái GPIO của firmware, không đo tiếp điểm hoặc tải. MAC allowlist chưa phải xác thực mật mã; ESP-NOW hiện chưa mã hóa.

## AI tại gateway và sự kiện

AI là worker riêng, không khởi động camera cùng server và không đưa ACK giả vào Serial. HTTP cùng các kiểm tra Host/Origin của API hiện tại:

| Method | Path | Body / kết quả |
| --- | --- | --- |
| GET | `/api/ai/sources` | `{"videos":["deskbuddy-demo.avi"]}`; chỉ tên file trong data/videos |
| POST | `/api/ai/start` | `{"source":"video","file":"deskbuddy-demo.avi"}` hoặc `{"source":"camera","camera":0}` |
| POST | `/api/ai/stop` | `{}`; không nhận tham số khác |
| POST | `/api/ai/policy` | Một phần hoặc toàn bộ `{"confirm_samples":3,"away_after_s":30,"auto_off":false}` |
| GET | `/api/ai/preview.jpg` | Khung annotate gần nhất ở RAM; 404 nếu chưa có/đã stop |
| GET | `/api/events` | Tối đa 1000 sự kiện có ts, source, kind, data |

Start trả 202: yêu cầu được nhận, không chứng minh camera/model đã sẵn sàng. Xem `ai.status` và `ai.error` trong `/api/state`. Không có API HTTP để bên ngoài giả lập kết quả model. Camera index là integer 0–9, không nhận bool/string. Video phải là tên file được liệt kê, không nhận URL, path traversal hoặc symlink ra ngoài thư mục. Mỗi gateway chỉ có một phiên AI; đang chạy hoặc đang dừng thì start mới trả conflict.

Nguồn video phát lại dùng OpenCV HOG + SVM. Webcam dùng thêm YuNet khi HOG không tìm thấy vùng toàn thân và suy luận tối đa khoảng 2 Hz theo thời gian thực. Cần `confirm_samples` 1–20 mẫu liên tiếp, mặc định 3, để xác nhận hiện diện/không phát hiện. Bất kỳ mẫu dương tính nào hủy ngay cửa sổ vắng mặt trước đó. Ảnh lỗi/mất mẫu 3 giây đặt `presence=null` và xóa thời gian tích lũy. Không cộng thời gian offline vào `absence_s`. Một sự kiện `ai_away` được ghi mỗi lần vượt ngưỡng trong một chu kỳ vắng liên tục.

Chỉ webcam live, auto_off=true, mẫu còn fresh, đã xác nhận không phát hiện đủ ngưỡng và S3 relay online mới được tạo lệnh OFF. Video phát lại luôn bị chặn điều khiển, dù policy được bật. Nguồn AI không tự điều khiển ON. Lệnh OFF dùng vòng đời command/ACK hiện có; không thay reported state tại lúc tạo lệnh. Khi dừng bị backend capture chậm, trạng thái `stopping` giữ đến khi worker thực sự kết thúc; không khởi động nguồn mới trong lúc đó.

SQLite thêm bảng detected_events (giữ 5000 sự kiện mới nhất, dọn cùng chu kỳ hiện tại). Sự kiện AI có session UUID, source camera/video, model và replay; truy vấn API trả data đã decode. Telemetry model lưu local với device gateway-ai và simulated=false. Không lưu video webcam hoặc JPEG trong DB. Preview hiện tại chỉ nằm trong RAM; khung cuối của video hoàn thành còn xem được đến khi stop/start phiên mới.

Kết quả model được gộp vào Device API telemetry **DeskBuddy Gateway**, độc lập với child telemetry. Khi AI fresh, gửi khoảng 2 giây; khi status/presence/replay/policy ngưỡng đổi, gửi ngay ở lần tick tiếp theo. Heartbeat gateway thông thường vẫn 10 giây. Ví dụ các key bổ sung:

```json
{"ai_online":true,"ai_status":"running","ai_model":"opencv-hog-svm+yunet-2023mar","ai_replay":false,"ai_simulated":false,"ai_source":"camera","ai_frame_ts_ms":1800000000000,"ai_count":0,"ai_inference_ms":20.5,"ai_presence":false,"ai_absence_s":31,"ai_away":true,"ai_away_threshold_s":30}
```

`ai_svm_score` chỉ có khi model tìm được vùng, là SVM margin, không phải xác suất. `ai_count` là số vùng detector, không phải đếm người đã được xác minh. Khi unknown/offline, payload không có ai_presence/ai_absence_s, nhưng có ai_online=false/status tương ứng. CoreIOT có thể còn giữ Latest telemetry cũ cho key bị thiếu: bên tiêu thụ phải kiểm tra ai_online, status và frame timestamp, không đọc ai_presence một mình. `simulated` gốc của gateway vẫn nói về mode các board; `ai_simulated` và `ai_replay` mô tả riêng kết quả model/nguồn hình.

RuleChain email mới chỉ nhận nguồn camera live và frame lệch giờ server ≤15 giây; nguồn replay không tạo alarm live. Chỉ nhánh Created của alarm đi tới email, Updated không gửi. Gate email mặc định false; chưa có delivery verification hoặc bảo đảm retry SMTP. Xem coreiot/README.md để cấu hình và nghiệm thu; không suy ra T13 đã đạt chỉ từ việc tạo được alarm.
