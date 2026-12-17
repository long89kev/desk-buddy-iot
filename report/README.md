# Minh chứng cho báo cáo

Báo cáo môn học được viết bằng Word theo template của giảng viên và nộp riêng, không nằm trong repo.
Thư mục này chỉ giữ phần minh chứng mà báo cáo trích dẫn (Phụ lục B):

- `evidence/summary.json`: bản tóm tắt đã lọc thông tin nhạy cảm của lần thử AI bằng video phát lại,
  dữ liệu đọc lại từ CoreIOT và lần thử thông báo nhiệt độ (07/11/2026). Mỗi file nguồn có kèm SHA-256.
- `extract_evidence.py`: script tạo lại `summary.json` từ các bản ghi gốc trong `data/` (không commit):

  ```powershell
  .\.venv\Scripts\python.exe report\extract_evidence.py
  ```

Minh chứng nghiệm thu phần cứng ngày 17/12/2026 nằm ở `data/hardware-evidence/` và
[docs/hardware-acceptance.md](../docs/hardware-acceptance.md).
