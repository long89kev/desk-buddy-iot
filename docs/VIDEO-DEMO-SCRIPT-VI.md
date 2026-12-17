# Kịch bản quay demo Desk Buddy — 8–9 phút

Bản quay cho cấu hình thực tế ngày 17/12/2026: hai ESP32-S3, DHT22, CdS,
relay 4 kênh, LED/quạt DC, gateway Linux, CoreIOT và AI webcam laptop.
Lời thoại bên dưới có thể đọc trực tiếp. Người quay thao tác chậm, dừng 2–3 giây
ở mỗi kết quả để người xem đọc được. Đọc đúng số trên màn hình tại thời điểm quay.

## Chuẩn bị trước khi bấm quay — khoảng 5 phút

- Điện thoại quay ngang 1080p, đặt cố định để thấy laptop và mạch; bật quay màn
  hình laptop riêng nếu có. Đồng bộ hai bản bằng một tiếng vỗ tay đầu video.
  Nếu chỉ có điện thoại: quay toàn cảnh giới thiệu, rồi đưa gần màn hình ở các
  bước đọc số. Đảm bảo LED và cánh quạt nhìn thấy khi điều khiển.
- Giữ nguyên dây đã thử; dán giấy **S3 cảm biến**, **S3 relay**, **LED — CH1**,
  **Quạt — CH2**. DHT22/CdS dùng 3V3; module relay dùng 5V; tải dùng nguồn 12V/2A.
  Kênh 3/4 không có tải. Để cảm biến xa luồng hơi nóng laptop khi không thử nhiệt.
- Mở [gateway local](http://127.0.0.1:8766/): HARDWARE MODE, hai node online,
  MQTT connected. Cả bốn relay OFF. Đóng/thu gọn form token trước khi quay.
- Mở [dashboard CoreIOT hai S3](https://app.coreiot.io/dashboards/fdade4a0-fa22-11f1-a16f-f7ceb5b36005),
  [Inbox](https://app.coreiot.io/notification/inbox), và trang Alarms.
  Đóng trang credential; không quay token, mật khẩu hoặc màn hình đăng nhập.
- Webcam: chọn **Webcam**, camera 0; ngưỡng vắng **10 giây**, xác nhận **3 mẫu**;
  **Switch relays off after the threshold** bỏ chọn. Chờ thấy mình trong preview
  và trạng thái phát hiện người ổn định. Người thử ngồi đủ sáng, hướng mặt về camera.
- Chuẩn bị một miếng bìa đục và đèn pin điện thoại cho CdS. Dùng điện thoại khác
  làm đèn nếu điện thoại chính đang quay. Không rút dây để minh họa.
- Trước khi quay mục AI cloud: trong Root phải có **Save Timeseries → Success →
  Desk Buddy live AI absence**, node trỏ tới **Desk Buddy - Live AI absence (Web)**,
  và đã Save. Đây là bước còn cần xác minh ở thời điểm soạn kịch bản.
  Nếu chưa xong, dùng lời thoại dự phòng ở mục 6; không gọi cảnh báo cloud AI là đã đạt.
- Các cảnh nhiệt và watchdog có thời gian chờ. Có thể quay riêng rồi ghép; hiện
  nhãn “tua nhanh thời gian chờ” khi cắt ngắn, giữ timestamp/sự kiện trước và sau.

## 1. 00:00–00:35 — Mở đầu và mục tiêu

**Hình:** toàn cảnh người trình bày, laptop, hai bo, cảm biến, LED và quạt.

**Lời thoại:**

> Xin chào thầy và các bạn. Đây là Desk Buddy, mô hình quản lý góc bàn học và
> làm việc. Hệ thống đo nhiệt độ, độ ẩm và mức ánh sáng, cho phép điều khiển
> đèn và quạt từ giao diện local hoặc CoreIOT. Laptop còn chạy AI webcam để
> phát hiện người trong khung hình và hỗ trợ cảnh báo khi không phát hiện người
> trong một khoảng thời gian. Video này minh họa với hai ESP32-S3 và tải DC thật.

**Chữ trên video:** `Desk Buddy | Hai ESP32-S3 · DHT22 · CdS · CoreIOT · AI webcam`.

## 2. 00:35–01:20 — Giới thiệu kiến trúc và phần cứng

**Hình:** cận từng bo; dùng ngón tay chỉ, không chạm chân điện.

**Thao tác:** chỉ DHT22 → CdS → S3 cảm biến nối USB → S3 relay → LED/quạt.

**Lời thoại:**

> Bo thứ nhất đọc DHT22 và quang trở CdS, đồng thời nối USB Serial với laptop.
> Hai bo trao đổi lệnh và phản hồi qua ESP-NOW. Bo thứ hai điều khiển module
> relay bốn kênh: kênh 1 nối LED qua điện trở 2,2 kilo-ohm; kênh 2 nối quạt
> 12 volt, 0,15 ampe. Hai kênh còn lại đã kiểm tra tiếp điểm, chưa nối tải.
> Laptop chạy gateway Python, lưu lịch sử và kết nối CoreIOT bằng MQTT TLS
> cổng 8883. AI cũng xử lý tại laptop; CoreIOT chỉ nhận kết quả phát hiện.

**Chữ/sơ đồ chèn:**

`DHT22 + CdS → S3 cảm biến ↔ ESP-NOW ↔ S3 relay → LED / quạt`

`S3 cảm biến ↔ USB ↔ Gateway laptop ↔ MQTT TLS ↔ CoreIOT`

`Webcam → AI trên laptop → kết quả phát hiện → CoreIOT`

## 3. 01:20–02:10 — Đọc dữ liệu cảm biến thật

**Hình:** local Overview, có nhãn HARDWARE MODE và hai node online.

**Thao tác:**

1. Chỉ ba số nhiệt độ, độ ẩm, ánh sáng; đọc số hiện tại.
2. Che kín mặt CdS bằng bìa 5–8 giây; quay số ánh sáng giảm.
3. Bỏ che, rọi đèn cách khoảng 5–10 cm trong 5–8 giây; quay số tăng.
4. Bỏ đèn, để cảm biến bình thường; chỉ biểu đồ lịch sử.

**Lời thoại:**

> Gateway đang ở chế độ phần cứng. Nhiệt độ hiện tại là … độ C, độ ẩm … phần
> trăm. Đây là dữ liệu DHT22 gửi từ bo, không dùng kịch bản giả lập.
> Khi che quang trở, mức sáng giảm; khi rọi đèn, mức sáng tăng. Giá trị này là
> phần trăm ánh sáng tương đối, chưa phải lux đã hiệu chuẩn. Gateway lưu số đo
> để xem biến đổi trên biểu đồ và xuất lịch sử.

**Kết quả cần bắt hình:** giá trị ánh sáng ở cả hai điều kiện, biểu đồ thay đổi,
hai node online. Không đọc cố định các số 24/95% của phiên thử trước.

## 4. 02:10–03:05 — Điều khiển LED và quạt từ local

**Hình:** chia đôi màn hình giao diện và mạch, hoặc quay đủ rộng để thấy cả hai.

**Thao tác:**

1. Bấm bật LED kênh 1, đợi Acknowledged và LED sáng; giữ khoảng 4 giây rồi tắt.
2. Bấm bật quạt kênh 2, đợi Acknowledged và quạt quay; giữ khoảng 4 giây rồi tắt.
3. Mở Command history, chỉ hai lệnh mới và trạng thái đã xác nhận.

**Lời thoại:**

> Tôi bật đèn từ dashboard local. Gateway gửi lệnh xuống bo và chờ ACK rồi mới
> xác nhận trạng thái. LED thực tế sáng, và tắt khi gửi lệnh tắt.
> Tương tự, quạt chạy ở kênh 2 và giảm tốc rồi dừng sau khi tắt.
> ACK xác nhận GPIO trên bo relay; việc LED và quạt hoạt động được quan sát
> trực tiếp, hệ thống chưa đo riêng dòng điện của tải.

**Kết thúc cảnh:** cả LED và quạt OFF. Không bật/tắt quạt liên tục để lấy hiệu ứng.

## 5. 03:05–04:00 — Telemetry và điều khiển hai chiều qua CoreIOT

**Hình:** chuyển sang dashboard cloud, giữ địa chỉ app.coreiot.io nhìn thấy.

**Thao tác:**

1. Chỉ nhiệt độ/độ ẩm/ánh sáng, nhãn THIẾT BỊ THẬT và hai node online.
2. Bấm **Đèn bàn · Bật**, đợi thẻ BẬT và LED sáng; bấm **Tắt**.
3. Bấm **Quạt bàn · Bật**, đợi thẻ BẬT và quạt quay; bấm **Tắt**.
4. Trở local Command history, chỉ source **CoreIOT** và Acknowledged của lệnh vừa bấm.

**Lời thoại:**

> Trên CoreIOT, cảm biến thuộc child desk-main, relay thuộc child relay-s3.
> Tôi gửi lệnh trực tiếp từ dashboard cloud. Lệnh đi qua MQTT, gateway và
> ESP-NOW tới bo relay. Phản hồi từ bo được đưa trở lại cloud; các thẻ trạng
> thái cập nhật theo phản hồi này. Lịch sử local cho biết lệnh vừa rồi có nguồn
> CoreIOT và đã được bo xác nhận.

**Kết quả:** hai tải thật phản ứng, reported state đúng, cả bốn relay cuối cảnh OFF.

## 6. 04:00–05:35 — AI webcam: có người → rời bàn → quay lại

**Hình:** local Gateway AI và preview webcam; sau đó Alarms/Inbox CoreIOT.

**Thao tác nếu nhánh cloud đã cấu hình và kiểm tra xong:**

1. Ngồi trước webcam 5 giây, quay preview có vùng phát hiện và trạng thái có người.
2. Chỉ nguồn **Live webcam**, model **HOG + SVM + YuNet**, ngưỡng **10 giây**,
   tùy chọn tự tắt relay đang bỏ chọn.
3. Đứng hẳn ra khỏi khung hình, không chỉ cúi đầu; giữ cảnh không có người
   tối thiểu 15 giây. Quay bộ đếm vắng và sự kiện AI. Có thể nhờ người khác bấm tab.
4. CoreIOT → Alarms: tìm **DeskBuddy No Person Detected**, originator
   **DeskBuddy Gateway**, severity **Warning**, trạng thái Active.
5. CoreIOT → Notification center → Inbox: quay **New alarm 'DeskBuddy No Person
   Detected'** với timestamp của lượt vừa thử. Đây là rule mặc định New alarm;
   không nói có thông báo tiếng Việt riêng nếu chưa tạo template đó.
6. Quay lại ngồi trước webcam, hướng mặt về camera, giữ 5–10 giây.
   Quay local phát hiện người trở lại và alarm cloud chuyển Cleared.
   Refresh bảng nếu cần, không bấm Clear thủ công để thay phép thử.

**Lời thoại:**

> Webcam laptop đang được xử lý trực tiếp, không phải video mẫu. Khi phát hiện
> người, hệ thống ghi nhận hiện diện. Tôi đặt ngưỡng thử 10 giây để minh họa.
> Bây giờ tôi rời hẳn khỏi khung hình. Sau khi không phát hiện người đủ ngưỡng,
> gateway gửi kết quả lên CoreIOT để tạo cảnh báo.
> Đây là alarm và thông báo vừa nhận. Khi tôi quay lại và AI xác nhận có người,
> cảnh báo được clear. AI có thể bỏ sót do góc nhìn hoặc ánh sáng; “không phát
> hiện người” không khẳng định chắc chắn căn phòng không có người.

**Nếu AI cloud chưa hoàn tất: dùng đúng đoạn thay thế này, khoảng 45 giây:**

> AI webcam đang chạy tại laptop. Tôi minh họa trạng thái có người, không phát
> hiện người và bộ đếm vắng trên local. Phần chain cảnh báo AI trên CoreIOT
> đang được tích hợp, chưa có minh chứng tạo/clear và nhận thông báo trong
> lượt này. Cảnh báo cloud đã kiểm chứng ở phần nhiệt độ tiếp theo.

Khi dùng đoạn thay thế: bỏ thao tác 4–6 trên cloud; quay local và kết quả thật.
Nếu đang ngồi mà chưa phát hiện ổn định, chỉnh ánh sáng/góc camera rồi quay lại;
không nhận trạng thái Unknown thành “vắng mặt”. Không bật auto-off để bù thiếu alarm.

## 7. 05:35–06:35 — Cảnh báo nhiệt độ và thông báo đã kiểm chứng

**Cách quay nhanh, không phải chờ gia nhiệt lần nữa:** quay các hàng lịch sử thật
trên Alarms/Inbox ngày 17/12/2026. Hiện nhãn **“Minh chứng lượt thử trước —
17/12/2026, ngưỡng thử 33/32°C”**; đọc rõ đây là lịch sử, không diễn là sự kiện mới.

**Thao tác:**

1. Inbox chọn **All** nếu thông báo đã đọc. Tìm lượt **21:28:01**.
2. Chỉ thông báo **DeskBuddy: cảnh báo nhiệt độ** và New alarm cùng thời điểm.
3. Chỉ thông báo clear **21:31:32**, hoặc alarm tương ứng Cleared.
4. Chỉ cấu hình gốc đã khôi phục **>30°C tạo / ≤29°C clear**, hoặc hình export
   được ghi rõ là cấu hình đã đối chiếu. Không sửa rule trong lúc đọc lịch sử.

**Lời thoại:**

> Đây là minh chứng lượt thử cảm biến thật trước khi quay. Do nhiệt độ phòng
> trên 30 độ C, chúng tôi đã tạm đặt báo trên 33 độ và clear ở 32 độ.
> Làm ấm DHT22 bằng bàn tay đưa số đo lên 33,4 độ, tạo alarm và thông báo lúc
> 21 giờ 28 phút 01 giây. Bỏ tay cho cảm biến nguội tự nhiên, alarm tự clear
> lúc 21 giờ 31 phút 32 giây. Sau thử đã trả cấu hình về 30 và 29 độ.
> Hai dòng New alarm và DeskBuddy xuất phát từ hai rule thông báo; không phải
> thông báo gửi liên tục theo mỗi mẫu đo. Chúng tôi chưa thử hạ vật lý xuống 29 độ.

**Nếu cần quay lại gia nhiệt trực tiếp:** quay thành cảnh bổ sung riêng. Trước
quay phải lưu ngưỡng thử >33/≤32°C, chờ baseline ≤32°C và alarm cũ clear; làm
ấm bằng tay tới >33°C, quay alarm/Inbox mới; bỏ tay chờ ≤32°C và clear; trả
ngưỡng gốc sau thử. Đối chiếu số thực tế; không dùng máy sấy nóng cho nhanh.
Chèn tua nhanh có nhãn nếu cần. Không thay dữ liệu thật bằng scenario simulation.

## 8. 06:35–07:35 — Watchdog khi gateway mất liên lạc

**Quay cảnh này cuối các phần cần cloud**, vì dừng gateway sẽ mất credential MQTT
trong RAM. Giữ nguồn USB các bo, nguồn module relay và nguồn 12V cho tải.
Nhờ người giữ camera quay liên tục LED/quạt và đồng hồ bấm giờ.

**Thao tác:**

1. Bật LED1 và quạt2 từ local, đợi ACK và quay cả hai tải đang chạy.
2. Dừng riêng tiến trình gateway bằng SIGINT. Nếu dùng PID file của phiên này,
   kiểm tra trước khi dừng:

   ```bash
   cd desk-buddy-iot
   ps -p "$(cat data/gateway-hardware.pid)" -o pid,args
   ```

   Chỉ khi dòng hiện đúng `gateway.server --mode hardware ... --port 8766` mới chạy:

   ```bash
   kill -INT "$(cat data/gateway-hardware.pid)"
   ```

   Nếu gateway chạy trực tiếp trong terminal, dùng Ctrl+C ở đúng terminal đó.
   Không rút nguồn relay để thay cho mất liên lạc.
3. Quay liên tục khoảng 8 giây: LED tắt, quạt giảm tốc và dừng dù nguồn còn.
4. Khởi động lại gateway, chờ heartbeat thật; xác nhận hai tải vẫn OFF:

   ```bash
   cd desk-buddy-iot
   python3 -m gateway.server --mode hardware --serial-port '/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_7C:E8:B1:B2:6C:CC-if00' --port 8766
   ```

   Lệnh chạy foreground và không tự cập nhật PID file. Không dùng lại PID file
   cũ cho phiên foreground. Muốn cloud nối lại thì nhập token trong form local,
   chọn 8883/TLS; thao tác token ngoài đoạn quay.

**Lời thoại:**

> Khi gateway hoạt động, LED và quạt đang bật. Tôi dừng riêng phần mềm gateway,
> nguồn hai bo và nguồn tải vẫn giữ nguyên. Nếu không nhận lệnh duy trì liên lạc,
> watchdog trên bo relay đưa các đầu ra về OFF sau khoảng 5 giây. Sau khi gateway
> khởi động lại, tải không tự bật lại lệnh cũ.

Đọc thời gian thực tế của cảnh quay; không gán số 4,602 giây của phiên trước cho
một lượt mới chưa đo. Nếu dùng minh chứng cũ, ghi rõ nhãn lịch sử và nguồn.

## 9. 07:35–08:20 — Mã nguồn, kiểm thử và kết thúc

**Hình:** repo private demo → trang CI xanh đã kiểm chứng → toàn cảnh mạch.

**Thao tác:** mở [trang Actions](https://github.com/long89kev/desk-buddy-iot/actions) (chọn bản CI xanh mới nhất),
chỉ bốn job Ubuntu/Windows/AI/firmware. Đây là kết quả commit **4339a53**;
không nói mọi commit mới đều xanh nếu chưa kiểm. Mở file tiến độ hoặc bảng nghiệm thu.

**Lời thoại:**

> Mã nguồn, hướng dẫn lắp và minh chứng thử được lưu trong GitHub private.
> Bản sửa MQTT đã qua CI trên Ubuntu, Windows, AI và cả năm cấu hình firmware.
> Hệ thống đã thử cảm biến thật, điều khiển tải local và cloud, ACK hai chiều,
> watchdog mất liên lạc và cảnh báo nhiệt độ. [Nếu AI cloud đã đạt: Chúng tôi
> cũng đã minh họa một chu kỳ cảnh báo từ webcam thật.]
> Giới hạn hiện tại gồm độ chính xác ánh sáng chưa hiệu chuẩn, AI phụ thuộc
> ánh sáng và góc nhìn, và chưa thử độ bền tải dài hạn. Cảm ơn thầy và các bạn.

**Khung hình cuối:** LED/quạt OFF, không hiện token; chèn link repo/video theo
quyền truy cập của giảng viên. Không nói đã triển khai OTA/TinyML/voice hay email
nếu chỉ có Web notification. Nguồn code có AI hỗ trợ được khai báo trong báo cáo.

## Bảng tự kiểm khi dựng video

| Cảnh | Bằng chứng phải nhìn thấy | Đánh dấu |
| --- | --- | --- |
| Phần cứng | Hai S3, DHT22, CdS, module relay, tải LED/quạt | ☐ |
| Cảm biến | HARDWARE MODE; che/rọi làm light thay đổi đúng chiều | ☐ |
| Local | Bật/tắt hai tải thật; ACK trong lịch sử | ☐ |
| Cloud | URL CoreIOT, nguồn thật, RPC tới tải và state phản hồi | ☐ |
| AI | Live webcam, phát hiện/không phát hiện; cloud chỉ nhận nếu thực sự đã thấy | ☐ |
| Nhiệt | Nguồn lịch sử/lượt mới ghi rõ; alarm + Inbox + clear đúng timestamp | ☐ |
| Watchdog | Không cắt giữa lúc dừng gateway và tải nhả; nguồn tải còn | ☐ |
| CI | Đúng run/commit có bốn job xanh | ☐ |
| Kết thúc | Tải OFF; token không xuất hiện; video 5–10 phút, tiếng nói rõ | ☐ |

Nếu chỉ còn 5–6 phút: rút phần giới thiệu còn 20 giây, kiến trúc 30 giây,
chỉ đọc số nhiệt/ẩm một lần; giữ đầy đủ bằng chứng local/cloud/watchdog.
AI cloud chưa xong thì dùng đoạn dự phòng ngắn, giữ minh chứng nhiệt lịch sử.
Không quay lại nhiều lần cảnh quạt bật/tắt để kéo dài video.
