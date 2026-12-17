> Cập nhật phần cứng 17/12/2026: gateway thực tế đã kết nối app.coreiot.io bằng
> MQTT TLS cổng 8883, hai node desk-main/relay-s3 Active và telemetry DHT22/CdS
> được đối chiếu trên UI. Dashboard phần cứng mới đã import và kiểm chứng:
> `import/desk_buddy_dashboard_s3_hardware_vi.json`, tạo lại bằng
> `python3 coreiot/build_hardware_dashboard.py` sau gói cơ sở.
> Bản này dùng light (%), relay-s3 và thẻ nguồn dữ liệu thay presence child lịch sử.
> [Mở dashboard cloud](https://app.coreiot.io/dashboards/fdade4a0-fa22-11f1-a16f-f7ceb5b36005).
> LED kênh 1/quạt kênh 2 đã bật/tắt từ cloud, người dùng xác nhận tải chạy đúng;
> thẻ reported state và biểu đồ đã cập nhật trực tiếp sau reload.
> Cửa sổ 30 phút dùng aggregation NONE (20000 mẫu); cấu hình AVG kế thừa gây
> biểu đồ trống/aggMap trên instance này. Root Rule Chain được đọc, không sửa.
> Giữ gateway Linux chạy và hai bo có nguồn. Token chỉ ở RAM, cần nhập lại
> tại http://127.0.0.1:8766 khi khởi động lại gateway. Không lưu token vào repo.
> Chi tiết và giới hạn nghiệm thu: docs/verification.md.
>
> Cảnh báo cảm biến thật 17/12: tạm thử >33/≤32°C vì phòng ~31°C. Làm ấm bằng
> bàn tay tới 33,4°C tạo alarm/thông báo lúc 21:28:01, người dùng xác nhận nhận;
> nguội tự nhiên về ≤32°C tự clear lúc 21:31:32. Đã khôi phục filter/tên gốc
> >30/≤29°C; room vẫn >30°C nên alarm mới lúc 21:32:53 là đúng cấu hình gốc.
> Chưa thử hạ vật lý xuống ≤29°C; xem docs/PROGRESS-2026-12-17.md.

> Cập nhật 09/12/2026: chỉ dùng hai ESP32-S3, child ID `desk-main` và `relay-s3`.
> Import dashboard mới và kiểm tra alias/RPC/realtime. Minh chứng cloud lịch sử ở ID cũ
> không thay thế kiểm chứng lại cấu hình này. Không tự sửa/xóa thiết bị cũ trên cloud.

# Desk Buddy — dashboard và RuleChain CoreIOT

## T13 — thông báo Web trong Notification center (phương án chính)

Người dùng đã cấu hình Notification center và xác nhận nhận **đúng một thông báo DeskBuddy** trong chu kỳ thử nhiệt độ giả lập ngày 07/11/2026. Chọn kênh **Web**, thông báo vào Inbox/chuông của chính tài khoản người dùng, không cần SMTP hoặc dashboard cloud. Đã kiểm tra một chu kỳ; chưa nghiệm thu với cảm biến thật. Gói email bên dưới là tùy chọn, tiếp tục giữ gate tắt.

Dùng alarm đã có **DeskBuddy High Temperature** để thử trước, không cần import chain AI/email mới:

1. **Recipients → Add**: đặt tên `DeskBuddy Self`, chọn **Platform users** và chọn chính user đang đăng nhập. Tránh chọn tất cả user/tenant administrator khi chưa lọc rõ người nhận.
2. **Templates → Add**: tên `DeskBuddy Temperature Web`, loại **Alarm**, phương thức chỉ **Web**. Tiêu đề `DeskBuddy: cảnh báo nhiệt độ`; nội dung `Nhiệt độ bàn vượt ngưỡng 30 °C. Mở dashboard local để kiểm tra.` Không cần biến template hoặc đường dẫn tài khoản. Lưu template.
3. **Rules → Add**: tên `DeskBuddy Temperature Notify`, trigger **Alarm**, template vừa tạo, recipient `DeskBuddy Self`. Nếu có escalation stages, chỉ một stage, delay 0 giây. Lọc **Alarm type list = DeskBuddy High Temperature**, **Alarm severity = Major**, **Notify on = Alarm created**. Không chọn các sự kiện cập nhật/clear/acknowledge hoặc Any type. Bật rule và lưu. Tên nút có thể khác theo phiên bản CoreIOT.

Nghiệm thu sau khi cấu hình:

- Kết nối lại MQTT trong form local nếu trạng thái chưa connected. Không dán access token vào chat.
- Để scenario normal, chờ alarm cũ clear. Sau đó chuyển hot, chờ alarm mới và thông báo xuất hiện ở **Inbox/chuông đúng user**. Giữ hot để kiểm tra không lặp theo từng telemetry. Alarm active có sẵn từ trước lúc tạo notification rule không chứng minh rule mới đã phát thông báo.
- Trả normal để clear, rồi thử thêm một chu kỳ hot. Lưu ảnh Inbox, thời điểm, alarm tương ứng và log gateway; không chỉ chụp bảng Alarms. Không gửi thông báo thủ công để thay thế kiểm tra tự động theo ngưỡng.
- Phép thử simulator chứng minh luồng logic/thông báo với dữ liệu giả lập, chưa thay thế demo nguồn đo thật khi hoàn thiện phần cứng. Chỉ đánh dấu T13 đã kiểm chứng khi thực sự thấy thông báo được nhận.

Khi chain AI đã import và có dữ liệu webcam thật, có thể tạo rule/template Web riêng cho alarm `DeskBuddy No Person Detected`, severity Warning. Không cần bật nhánh email trong chain để dùng Web. Không tạo đồng thời nhiều rule trùng cùng alarm/người nhận; nếu nhận trùng, kiểm tra cả notification rule mặc định của tenant, không xóa hoặc tắt rule dùng chung một cách tùy tiện.

Nguồn cấu hình: [Notification center](https://thingsboard.io/docs/user-guide/notifications/) và [Alarm notification trigger](https://thingsboard.io/docs/reference/notification-system/rule-triggers/#alarm).

## AI local và cảnh báo email — tùy chọn khi có SMTP

Dashboard local là giao diện chính. Gói này không yêu cầu sửa dashboard CoreIOT hoặc xử lý lỗi realtime đang tạm gác.

`import/desk_buddy_ai_absence_email_rule_chain.json` là chain **không root**, nhận telemetry AI từ **DeskBuddy Gateway**. Nó chỉ nhận kết quả webcam trực tiếp, `ai_online:true`, `ai_replay:false`, `ai_simulated:false`, `ai_presence` boolean và frame timestamp lệch server không quá 15 giây. Đồng hồ laptop/server cần đúng. Filter mặc định yêu cầu metadata.deviceName là DeskBuddy Gateway; nếu đổi tên gateway, sửa điều kiện này cho khớp. Telemetry video mẫu sẽ bị bỏ qua để không sinh cảnh báo live.

Khi `ai_absence_s >= ai_away_threshold_s` (ngưỡng trong 5–3600 giây), chain tạo **DeskBuddy No Person Detected**, WARNING. Chỉ khi có người được xác nhận mới clear. Mất camera, stop, stale, hoặc không biết hiện diện không được diễn giải là đã bình thường trở lại; alarm đang active được giữ đến khi có dữ liệu xác nhận hồi phục.

Nhánh email nối **Create alarm → Created → gate → To Email → Success → Send Email**. Không nối Updated vào email, tránh gửi mỗi 2 giây. Gate mặc định `return false;`, địa chỉ dùng `example.invalid`, không có mật khẩu. Chưa import vào tài khoản, chưa gửi email và chưa xác minh T13 live.

Các bước hoàn thiện trên CoreIOT:

1. Import file chain mới trong Rule Chains. Giữ `root:false`; không thay Root hiện có.
2. Trong Root, thêm Rule chain node trỏ đến chain mới, nối thêm **Save Timeseries → Success**. Giữ nguyên các nhánh cũ, bao gồm chain nhiệt độ.
3. Trong **Prepare no-person email**, điền from/to thật. Không lấy người nhận từ telemetry. Nội dung cảnh báo nói đây là kết quả ML, không khẳng định phòng trống.
4. Trong **Send email using configured SMTP**, dùng SMTP hệ thống nếu lab đã cấu hình. Nếu chưa có, chọn custom SMTP và nhập trực tiếp vào CoreIOT. Không ghi mật khẩu vào source hoặc chat. Chưa có SMTP thì giữ gate tắt; alarm vẫn dùng được.
5. Sau khi kiểm tra đúng người nhận và cấu hình SMTP, đổi gate thành `return true;`. Gate trước đó tắt thì alarm đã active sẽ không tự gửi bù; cần có một chu kỳ clear rồi tạo mới để thử.
6. Kết nối MQTT gateway bằng token nhập trên form local, mở webcam và thử cảnh có người → không phát hiện đủ ngưỡng → có người. Kiểm tra Latest telemetry **DeskBuddy Gateway**, alarm Active/Cleared, debug Success/Failure của Send Email và hộp thư nhận. Không dùng việc alarm xuất hiện để kết luận email đã đến.
7. Giữ cảnh không phát hiện thêm một khoảng để kiểm tra không spam. Cho người trở lại để clear, sau đó thử thêm chu kỳ mới. Lưu ảnh hộp thư, alarm ID/thời gian và log nguồn để làm minh chứng.

Node Created chống gửi lặp trong một lần alarm active; chưa có retry/outbox bảo đảm email được giao nếu SMTP lỗi. Khi lỗi cần xem debug và sửa cấu hình, không mặc định báo đã gửi. Chưa đo thời gian giao email hoặc cấu hình được SMTP trên instance lab.

Tạo lại và kiểm tra gói mà không đụng tài khoản:

```powershell
.\.venv\Scripts\python.exe coreiot\build_ai_alerts.py
node tests/test_ai_alert_package.cjs
```

Schema mail và các quan hệ Created/Updated dựa trên tài liệu/source chính thức: [Create Alarm](https://thingsboard.io/docs/reference/rule-engine/nodes/action/create-alarm/), [To Email](https://thingsboard.io/docs/reference/rule-engine/nodes/transformation/to-email/), [Send Email](https://thingsboard.io/docs/reference/rule-engine/nodes/external/send-email/), [TbMsgToEmailNode v3.8.1](https://github.com/thingsboard/thingsboard/blob/v3.8.1/rule-engine/rule-engine-components/src/main/java/org/thingsboard/rule/engine/mail/TbMsgToEmailNode.java). Cần kiểm tra khả năng tương thích khi import trên phiên bản CoreIOT lab thực tế.

Bộ JSON import được tạo từ cấu trúc export và widget hệ thống chính thức của ThingsBoard. **RPC đã được kiểm tra live với relay 1**: người dùng bật/tắt trên CoreIOT, gateway ghi nhận source coreiot và simulator ACK. Sau đó phát hiện thẻ reported state có lỗi chuyển kiểu boolean/0/1; bản **Status v3** sửa cả hiển thị và target RPC, đang chờ xác nhận hiển thị live. RuleChain đã tạo alarm Active rồi tự chuyển Cleared khi nhiệt độ bình thường. Thao tác UI do người dùng thực hiện vì công cụ browser của agent không hoạt động. Chi tiết kiểm tra ở `docs/verification.md`.

## File để import

- `import/desk_buddy_dashboard_vi.json`: dashboard tiếng Việt.
- `import/desk_buddy_dashboard_en.json`: cùng dashboard, nhãn tiếng Anh. Chọn một trong hai để import trước.
- `import/desk_buddy_dashboard_vi_rpc_fix.json` và bản EN tương ứng: bản có tên kết thúc **RPC v2**, để phân biệt khi tài khoản đã import bản dashboard ban đầu có lỗi target RPC. Cả file gốc ở trên cũng đã được sửa.
- `import/desk_buddy_dashboard_vi_status_fix.json` và bản EN tương ứng: bản **Status v3**, có cả sửa RPC và chuẩn hóa boolean/0/1 cho các thẻ trạng thái. Dùng bản này nếu thẻ báo OFF dù Latest telemetry báo true/1.
- `import/desk_buddy_temperature_rule_chain.json`: RuleChain nhiệt độ riêng, không phải Root.
- `import/manifest.json`: thông tin gói; **không import file này vào CoreIOT**.

## 1. Import dashboard

1. Trong CoreIOT, vào **Dashboards** → dấu **+** → **Import dashboard**.
2. Chọn `C:\Users\NCPC\Documents\IOT\coreiot\import\desk_buddy_dashboard_vi.json` rồi Import.
3. Mở dashboard **Desk Buddy — Góc bàn thông minh**.
4. Nếu dữ liệu trống, vào Edit dashboard → **Entity aliases**. Có ba alias cần trỏ đến đúng các device đang tồn tại:

| Alias | Tên device |
| --- | --- |
| desk-main | desk-main |
| relay-s3 | relay-s3 |
| DeskBuddy Gateway | DeskBuddy Gateway |

Alias dùng bộ lọc tên, không chứa UUID của tài khoản khác. Nếu tên gateway thực tế khác hoặc có nhiều thiết bị trùng tên, sửa alias thành **Single entity**, chọn đúng device và Save.

Dashboard có 24 widget:

- Thẻ nhiệt độ, độ ẩm, ánh sáng và hiện diện.
- Ba biểu đồ 30 phút riêng từng đại lượng, không trộn các đơn vị lên cùng trục.
- Gateway running và số node online, lấy từ heartbeat gateway.
- Bốn thẻ trạng thái relay đã xác nhận và tám nút On/Off gửi RPC.
- Thẻ hiện diện từ webcam trực tiếp.
- Bảng alarm cho `desk-main`, hiển thị cả active và cleared để kiểm tra vòng đời.

### Hiện diện từ webcam

Widget webcam lấy `webcam_presence_state` từ alias **DeskBuddy Gateway**: `present`, `absent` hoặc `unknown`. Video phát lại, webcam dừng hoặc mất khung hình mới đều hiển thị `unknown`. Gateway không còn gửi telemetry Wi-Fi/CSI. Dữ liệu Wi-Fi cũ trên CoreIOT có thể còn trong lịch sử; cần import lại dashboard để bỏ widget cũ.

### Thử relay từ cloud

1. Giữ gateway Python local đang chạy và MQTT connected.
2. Bấm nút **Đèn bàn · Bật** trên dashboard CoreIOT.
3. Gateway local nhận RPC `setRelay` cho `relay-s3`, gửi tới simulator và chờ ACK.
4. Thẻ reported relay trên cloud đổi thành BẬT sau ACK/telemetry cập nhật; bấm Tắt để trả về trạng thái ban đầu.

Nút dùng RPC hai chiều, timeout 10 giây, không dùng persistent RPC. Gateway timeout thiết bị sau 8 giây. Nút On/Off không giả vờ cập nhật một toggle ngay khi bấm; thẻ trạng thái đọc telemetry đã xác nhận. Widget RPC Button hệ thống có thể chỉ hiển thị lỗi HTTP/timeout, không diễn giải `success:false` trong JSON phản hồi; dùng lịch sử lệnh local để xem lý do thất bại và trạng thái reported để biết thiết bị có thực thi hay không.

Không tạo getter RPC mới hoặc thay giao thức gateway hiện tại. Chỉ dùng `setRelay` với `{channel: 1..4, value: true|false}`.

### Nếu đã import bản đầu và thấy `undefined: undefined`

Bản đầu có lỗi cấu hình thiết bị đích: dùng `targetDeviceAliases`, trong khi subscription hiện tại cần `targetDevice: {type: "entity", entityAliasId: <alias relay-s3>}` hoặc cấu hình alias ID được hỗ trợ. Bản sửa có cả `targetDevice` và `targetDeviceAliasIds`; không chứa UUID device thật.

Import file có hậu tố `_rpc_fix.json`, mở dashboard **RPC v2** và thử lại. RuleChain, devices và token gateway không cần thay đổi. Bản dashboard cũ được giữ nguyên trong tài khoản; công cụ không xóa hay ghi đè lên nó.

### Nếu nút On hoạt động nhưng thẻ vẫn OFF

Đối chiếu `relay-s3` → Latest telemetry → `relay_1`. Nếu đã là true/1 và gateway đã ACK, kiểm tra hàm post-processing của data key. Bản đầu chỉ kiểm tra true hoặc chuỗi "true", nên dạng số 1 bị đưa vào nhánh OFF.

File **Status v3** chuẩn hóa true/false, số 1/0 và chuỗi tương ứng (kể cả 1.0/0.0); dữ liệu thiếu hoặc sai hiển thị “—”. Các thẻ presence, gateway_online và cả bốn relay dùng cùng cách xử lý. Có kiểm tra trực tiếp các hàm xuất ra JSON bằng Node. Import file `_status_fix.json` để lấy toàn bộ bản sửa; không cần sửa RuleChain hoặc token.

Nếu muốn giữ nguyên dashboard hiện tại, vào Edit dashboard → Edit thẻ trạng thái đèn → Data → data key relay_1 → phần post-processing và thay body bằng:

```javascript
var v = typeof value === 'string' ? value.trim().toLowerCase() : value;
if (v === true || v === 1 || v === 'true' || (typeof v === 'string' && /^1(?:\.0+)?$/.test(v))) return 'BẬT';
if (v === false || v === 0 || v === 'false' || (typeof v === 'string' && /^0(?:\.0+)?$/.test(v))) return 'TẮT';
return '—';
```

Giữ bật Use data post-processing function rồi Save widget và Save dashboard. Nếu dashboard dùng nhãn tiếng Anh, thay BẬT/TẮT bằng ON/OFF.

## 2. Import RuleChain tạo/clear alarm

1. Vào **Rule Chains** → dấu **+** → **Import rule chain**.
2. Chọn `C:\Users\NCPC\Documents\IOT\coreiot\import\desk_buddy_temperature_rule_chain.json`.
3. Import rồi mở **Desk Buddy - Temperature alarm** để xem sơ đồ. **Không chọn Make root.**
4. Mở **Root Rule Chain đang xử lý device profile của desk-main**. Giữ nguyên các node save telemetry, attributes và RPC đang có.
5. Thêm node loại **Rule chain**, đặt tên **Desk Buddy temperature**, chọn chain vừa import.
6. Nối **Save Timeseries** → node mới bằng quan hệ **Success** rồi Save. Đây là nhánh bổ sung sau khi dữ liệu đã lưu. Nếu Save Timeseries đã có nhánh Success khác, giữ nhánh đó và thêm nhánh mới.

Tùy phiên bản, node Rule chain có thể nằm trong nhóm Flow. Nếu Root của profile không có Save Timeseries, không xóa hay thay root để cố nối; cần xem export hiện tại để xác định nhánh telemetry tương ứng. Chỉ import chain mà chưa nối sẽ **không tự chạy**.

### Logic alarm

```text
Input
  -> Chỉ POST_TELEMETRY_REQUEST của desk-main, temperature là số hữu hạn
  -> temperature > 30 ?
       True  -> Create/update DeskBuddy High Temperature (MAJOR)
       False -> temperature <= 29 ?
                  True -> Clear cùng loại alarm, cùng originator
                  False -> Giữ trạng thái hiện tại
```

- Trên 30 °C tạo hoặc cập nhật **một alarm đang active** của cùng type/originator.
- Từ trên 29 đến 30 °C giữ trạng thái; không clear rồi tạo lại liên tục.
- 29 °C trở xuống clear alarm; không xóa lịch sử alarm.
- Dữ liệu không có nhiệt độ, chuỗi số, NaN, infinity, telemetry gateway/relay hoặc device khác bị bỏ qua tại nhánh này.
- Không tự bật quạt hoặc gửi email/Telegram. Quy tắc tự tắt khi rời bàn vẫn nằm ở laptop, chưa chuyển lên cloud.
- Alarm details lưu nhiệt độ, ngưỡng tạo/clear, số mẫu nóng và cờ simulated. Clear giữ details cũ và thêm clearedTemperature.

### Thử alarm từ đầu tới cuối

1. Trên dashboard local, chọn **Một ngày bình thường**. Cloud nhận nhiệt độ khoảng 27 °C.
2. Chọn **Nóng lên**. Chờ một nhịp telemetry và bảng alarm polling (khoảng 5 giây): phải có **DeskBuddy High Temperature**, MAJOR, Active.
3. Giữ nóng qua vài mẫu: cùng alarm được cập nhật, không tạo alarm mới mỗi 2 giây.
4. Chọn **Một ngày bình thường**: khi nhiệt độ xuống ≤29 °C, alarm chuyển Cleared.
5. Nếu không thấy alarm, kiểm tra: chain đã nối vào Root đúng profile chưa; relation có phải Success/True/False đúng chữ không; metadata deviceName có đúng desk-main không; đã Save cả hai chain chưa; bộ lọc thời gian của bảng alarm có bao phủ thời điểm test không.

Để biết alarm do cloud tạo, xem type chính xác **DeskBuddy High Temperature** trong bảng Alarms của CoreIOT. Dòng cảnh báo nhiệt độ trong nhật ký dashboard local là quy tắc local khác, không phải bằng chứng RuleChain cloud đã chạy.

## Tương thích và giới hạn

- Widget tham chiếu các loại hệ thống đã có lâu: Simple card, Timeseries Line Chart, RPC Button, HTML Card, Alarms table. Gói chứa cả `typeFullFqn` và bundle/type alias theo các định dạng export ThingsBoard.
- Các loại card/chart cũ được upstream đánh dấu deprecated nhưng vẫn có trong nguồn hiện tại. Nếu CoreIOT không có một widget type, không thể xác nhận tương thích chỉ bằng JSON parse; cần thay widget bằng loại có sẵn hoặc dùng một export từ chính instance đó.
- Hai file VI/EN là hai lựa chọn ngôn ngữ cloud; không có nút chuyển ngôn ngữ custom bên trong dashboard CoreIOT này. Nút VI/EN của dashboard local vẫn hoạt động như trước.
- Đã kiểm tra cấu trúc, alias, layout, RPC hai chiều và chạy các script alarm trên Node. Người dùng xác nhận dashboard có dữ liệu, RPC v2 bật/tắt relay 1 và alarm Active → Cleared; API gateway xác nhận lệnh từ cloud/ACK. Chưa thử riêng relay 2–4 trên cloud. Xem docs/verification.md.
- Gói không chứa token, password, device UUID hoặc tenant UUID thật. Không thay đổi Root Rule Chain hoặc device profile bằng script tự động.

## Tạo lại và kiểm tra

### Chẩn đoán lỗi phải reload mới thấy dữ liệu

Nếu tất cả widget chỉ đổi sau reload, không tiếp tục giả định đó là lỗi boolean của relay. So sánh cùng dashboard trong Chrome/Edge ngoài app; giữ gateway MQTT connected. Nếu lỗi cũng xảy ra ngoài app, Export Root Rule Chain đang dùng để kiểm tra chiến lược Save Timeseries và luồng thực tế.

Đọc một bản export bằng công cụ read-only (thay tên file bằng file thực tế):

```powershell
python coreiot/inspect_realtime.py coreiot/root_rule_chain.json --output coreiot/diagnostics/root_report.json
```

`processingSettings.webSockets.type=SKIP` là bằng chứng node được cấu hình bỏ qua thông báo realtime; `DEDUPLICATE` có thể giới hạn nhịp cập nhật. Cấu hình `ON_EVERY_MESSAGE` không tự chứng minh subscription browser đã hoạt động. Với schema cũ không có `processingSettings`, công cụ không tự kết luận bị tắt WebSocket và không thêm trường mới vào Root.

Endpoint trả HTTP 101 chỉ xác nhận WebSocket upgrade công khai, chưa xác minh JWT của người dùng hoặc nội dung push. Công cụ không sửa file gốc và chỉ in các trường chiến lược liên quan, không in cấu hình bí mật của những node khác.

```powershell
python coreiot/build_package.py
node tests/test_coreiot_package.cjs
```

Các file trong `references/` là tài liệu/mẫu upstream để đối chiếu, không phải file cần import. Không dùng một reference dashboard có alias của tài khoản mẫu.

## Nguồn

- [ThingsBoard widgets](https://thingsboard.io/docs/user-guide/widgets/).
- [Alarm create/clear với details và mẫu export](https://github.com/thingsboard/thingsboard.github.io/blob/master/docs/user-guide/rule-engine-2-0/tutorials/create-clear-alarms-with-details.md).
- [Widget types hệ thống](https://github.com/thingsboard/thingsboard/tree/master/application/src/main/data/json/system/widget_types).
- [Alias filter models](https://github.com/thingsboard/thingsboard/blob/master/ui-ngx/src/app/shared/models/alias.models.ts).

Mẫu có ghi attribution ThingsBoard; các file tham chiếu giữ nội dung upstream. Không bao gồm hoặc sửa code máy chủ CoreIOT/ThingsBoard.
