# Đấu tải DC thực tế — 17/12/2026

Trạng thái trước đấu tải: DHT22/CdS đã đọc thật, hai S3 online qua ESP-NOW,
bốn kênh relay có ACK và COM–NO đã đo đóng/mở không tải. Watchdog kênh 1 khi
dừng gateway đã nhả sau khoảng 4,97 giây, người dùng xác nhận nguồn vẫn còn.
Đã thử tải LED kênh 1 sáng/tắt đúng theo xác nhận người dùng. Quạt cũng đã thử một chu kỳ ngắn thành công; các phép đo nguồn/reset và ca mất link có tải trong bảng nghiệm thu còn mở.

## Linh kiện người dùng xác nhận

- Đèn là LED rời hai chân, sụt áp được người dùng mô tả khoảng 3,3 V.
- Điện trở nối tiếp 2,2 kΩ ("2 ký 2").
- Quạt 12 V, 0,15 A, người dùng xác nhận hai dây đỏ/đen; chưa có model.
- Nguồn tải người dùng đã đọc nhãn: 12 V DC, 2 A.
- Người dùng chưa có diode bảo vệ tải.
- Module relay vẫn dùng nguồn 5 V và jumper H, GPIO4–7 của S3 relay như hiện tại.

## Nhánh LED — kênh 1

Rút nguồn tải 12 V và nguồn các bo/module trước khi đổi dây. Tháo que đồng hồ
khỏi COM–NO. Tiếp điểm COM/NO là phần chuyển mạch tải, tách biệt VCC/GND/IN1–IN4.

| Từ | Đến |
| --- | --- |
| Nguồn 12 V (+) | COM kênh 1 |
| NO kênh 1 | Một đầu điện trở 2,2 kΩ |
| Đầu còn lại điện trở | Anode (+) LED |
| Cathode (−) LED | Nguồn 12 V (−) |
| NC kênh 1 | Để trống |

Với LED chưa cắt chân, chân dài thường là anode (+), chân ngắn/cạnh vỏ phẳng là
cathode (−). Nếu không xác định được cực, kiểm tra diode/ảnh trước khi cấp nguồn.
Điện trở không có cực, bắt buộc nằm nối tiếp với LED. Không nối LED trực tiếp vào 12 V.
Với nguồn 12 V và Vf≈3,3 V: I≈(12−3,3)/2200=3,95 mA;
P_R≈0,034 W, điện trở 1/4 W thông dụng có dư công suất cho nhánh này.
Đây là ước tính theo Vf được cung cấp, không phải đo dòng LED thực tế.

Nguồn 12 V không nối vào VCC relay, 3V3 hoặc GPIO. Nhánh tải qua tiếp điểm không
cần nối âm 12 V với GND ESP32. Không thay đổi dây GND chung giữa S3 relay và module
điều khiển hiện có. Chưa gắn quạt vào nhánh này.

Nếu đo đầu ra nguồn: dùng V DC, thang 20 V (hoặc auto DC), que đen COM, que đỏ V/Ω.
Không dùng chế độ thông mạch/Ω khi tiếp điểm đã nối nguồn tải.
Sau khi đấu khi đã ngắt nguồn, cấp lại nguồn USB/5 V cho bo/module để kiểm tất cả
relay OFF trước khi cấp 12 V cho nhánh LED. Chỉ thử ON khi đã xác nhận đấu xong.

## Nhánh quạt — kênh 2, thử ngắn có giám sát

Người dùng xác nhận quạt hai dây 12 V, 0,15 A (~1,8 W), nguồn 12 V–2 A và chưa có
diode ngoài. Chưa biết model/mạch bảo vệ nội bộ. Với relay cơ đang dùng, có thể
thử một chu kỳ ON 8 giây rồi OFF có giám sát; chưa coi cấu hình thiếu bảo vệ tải
là đã nghiệm thu độ bền. Mức xung/nhiễu tùy mạch quạt, không khẳng định zero risk.

Rút nguồn 12 V và nguồn bo/module trước khi thêm dây. Giữ nhánh LED ở kênh 1
nguyên trạng, lấy nguồn hai nhánh song song:

| Từ | Đến |
| --- | --- |
| Nguồn 12 V (+) | COM kênh 2 |
| NO kênh 2 | Dây (+) quạt, thường màu đỏ; kiểm cực theo nhãn |
| Dây (−) quạt, thường màu đen | Nguồn 12 V (−) |
| NC kênh 2 | Để trống |

Quạt không dùng điện trở 2,2 kΩ của nhánh LED. Không nối nguồn 12 V vào VCC/DC+
module, GPIO hoặc 3V3. Nguồn điều khiển giữ USB/5 V như đã kiểm tra. Âm nguồn tải
không cần nối GND ESP32 khi chỉ đi qua tiếp điểm cách ly. Cố định quạt và dây trước
khi chạy. Sau cấp nguồn với relay OFF, quạt phải chưa quay. Chưa gửi ON nếu dây/cực
chưa rõ hoặc quạt đã tự quay ở OFF.

Thử một lần ON khoảng 8 giây → OFF, quan sát quạt khởi động và ngừng được cấp điện
sau OFF. Cánh có thể còn quay trớn một lúc; ACK OFF không đồng nghĩa cánh dừng tức
thì. Dừng nguồn 12 V nếu dây/nguồn/quạt nóng bất thường, mùi lạ hoặc bo reset; không
đóng cắt liên tục để thử độ bền khi chưa chọn bảo vệ tải.

Trước vận hành lâu dài, đối chiếu model quạt và chọn biện pháp dập xung. Một phương
án cho tải DC phù hợp là diode song song ngược ngay phía quạt: cathode có vạch về
(+) quạt sau NO2, anode về (−) quạt. 1N4007 hoặc 1N5819 là ứng viên cho tải nhỏ
này; chọn theo dòng xung/điện áp và thông số thực tế. Diode trên cuộn relay của
module, nếu có, bảo vệ phần cuộn relay, không tự thay bảo vệ phía tải.

## Nguồn tham khảo

- [DigiKey: LED series resistor](https://www.digikey.com/en/resources/conversion-calculators/conversion-calculator-led-series-resistor).
- [Omron: relay surge protection](https://omronfs.omron.com/en_US/ecb/products/pdf/auto_precautions.pdf).
- [Vishay 1N4001–1N4007](https://www.vishay.com/docs/88503/1n4001.pdf).
- [Vishay 1N5817–1N5819](https://www.vishay.com/docs/88525/1n5817.pdf).


## Kiểm tra nhãn và đầu ra nguồn

Dòng OUTPUT tối đa là định mức của bộ nguồn, cần xem nhãn hoặc datasheet đúng model.
Không xác định định mức này bằng cách đặt đồng hồ thang A/mA trực tiếp qua hai cực:
đó là đo dòng kiểu nối tắt, có thể chập nguồn/hỏng cầu chì đồng hồ. Không thử chập
nguồn để đo dòng cực đại.

Đo điện áp đầu ra nếu cần: tháo nguồn khỏi tải, que đen COM, que đỏ V/Ω, thang
V DC 20 V hoặc auto DC. Chỉ chạm vào đầu ra DC có xác định cực (+)/(−), không mở
vỏ hay thao tác bên trong nguồn. Ghi điện áp, chụp nhãn/model để xác định định mức.
Biết được điện áp không đồng nghĩa đã biết khả năng cấp dòng.


## Xác nhận nguồn và thứ tự lắp thực tế

Người dùng đã tìm thấy nhãn nguồn 12 V–2 A. Dòng tải danh định dự kiến:
quạt 0,15 A + LED khoảng 0,004 A = 0,154 A, còn dư so với 2 A; chưa đo dòng khởi
động hoặc điện áp khi có tải. Tiến hành LED kênh 1 trước, quạt vẫn để rời.
Rút nguồn 12 V và USB/nguồn 5 V trước khi đổi dây; sau khi đấu, cấp lại USB/5 V
cho điều khiển và giữ nguồn 12 V chưa cắm để kiểm tra ban đầu.
Module relay vẫn dùng 5 V, không chuyển VCC/DC+ điều khiển sang nguồn tải 12 V.


## Kết quả thử LED

Ngày 17/12/2026: người dùng cấp 12 V khi kênh 1 OFF, LED tắt. ON qua gateway có ACK,
giữ 8 giây rồi OFF có ACK; người dùng xác nhận LED sáng khi ON, tắt khi OFF.
Cuối cả bốn relay OFF. Evidence trong data/hardware-evidence/led-ch1-loaded-test-*.
Chưa đo dòng LED; quạt và watchdog có tải đã được thử ở các mục sau.


## Kết quả thử quạt kênh 2

17/12/2026: người dùng đấu quạt qua COM2/NO2, xác nhận đang tắt trước thử. ON 8 giây
sau ACK rồi OFF có ACK; người dùng xác nhận quay khi ON, giảm tốc rồi dừng sau OFF,
không thấy bất thường. Snapshot sau OFF có cả hai bo online, bốn relay OFF. Chưa có
diode ngoài, chưa đo xung/dòng/áp nguồn hoặc thử độ bền. Không coi một lượt thành
công là chứng minh không có xung hoặc bảo vệ dài hạn đầy đủ.
Evidence tổng hợp: data/hardware-evidence/load-functional-acceptance-20261217.json.


## Kết quả watchdog có LED và quạt cùng chạy

17/12/2026: ON kênh 1 và 2 đều ACK, dừng phần mềm gateway nhưng giữ nguyên nguồn.
Heartbeat bo relay báo cả hai OFF sau khoảng 4,60 giây; người dùng xác nhận LED
tắt, quạt giảm tốc rồi dừng, nguồn vẫn còn. Restart gateway nối lại hai node,
cả bốn relay giữ OFF và người dùng xác nhận tải không tự bật lại. Đây là một ca
mất ping có tải; không phải đo xung, độ bền hoặc ca rút USB/mất nguồn relay.
Evidence: data/hardware-evidence/watchdog-loaded-ch1-ch2-20261217T134214Z.json.


## Sự cố LED sau các lượt thử trước — đã khắc phục dây theo người dùng

Người dùng báo relay vẫn click nhưng LED hết sáng. Chưa xác định nguồn, dây nối,
trở, LED hoặc tiếp điểm. Các kết quả trước là lịch sử, không chứng minh tình trạng
hiện tại. Ngắt 12 V trước khi thay dây hoặc dùng Ω/thông mạch.
Bước đầu: kiểm điện trở ngoài mạch (tách ít nhất một chân) ở thang Ω/20 kΩ; giá trị
mong đợi khoảng 2,2 kΩ. Sau đó mới kiểm nguồn và điện áp nhánh khi đã lắp lại.
Không quy lỗi cho diode/quạt hoặc LED mà chưa có phép đo.


Cập nhật: người dùng xác nhận LED chạy lại sau chỉnh dây; nguyên nhân được báo là
kết nối dây. Chẩn đoán LED được đóng theo báo cáo này, không thay linh kiện hay sửa
code. Những hướng dẫn đo lỗi ở trên chỉ giữ làm lịch sử, không phải yêu cầu đo tiếp.
Ngắt nguồn trước khi siết lại cọc vít hoặc chỉnh dây tải.
