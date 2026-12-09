# Desk Buddy

Đồ án IoT giám sát môi trường bàn làm việc và điều khiển thiết bị, sử dụng hai ESP32-S3, gateway Python và CoreIOT.

## Kiến trúc

- Bo cảm biến ESP32-S3: DHT20, CdS và cầu nối USB Serial/ESP-NOW; ID desk-main.
- Bo điều khiển ESP32-S3: module relay 4 kênh 5 V; ID relay-s3.
- Gateway trên laptop: xử lý dữ liệu, SQLite, giao diện VI/EN, AI tại gateway và kết nối MQTT tới CoreIOT.

## Thành viên

| Họ tên | MSSV |
| --- | --- |
| Nguyễn Tam Long | 23526944 |
| Trần Ngọc Bảo | 2352109 |
| Lê Nguyễn Gia Phúc | 2352931 |

Hướng dẫn cài đặt, cấu hình, nguồn tham khảo và kết quả kiểm thử được bổ sung cùng các thành phần mã nguồn tương ứng.
