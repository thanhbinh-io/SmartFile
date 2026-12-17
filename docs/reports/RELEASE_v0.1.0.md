# SmartFile v0.1.0 — Tìm và theo dõi tài liệu cục bộ

SmartFile giúp người dùng Windows tìm tài liệu dù chỉ nhớ một cụm từ trong bài. Sau khi quét thư mục, người dùng có thể xem đoạn trích và mở bản gốc từ kết quả. Lệnh watch cập nhật chỉ mục khi tệp thay đổi.

## Phạm vi kiểm chứng

Bản mã được kiểm tra là `d3a2391` trên main sau khi hợp nhất PR #5. Số liệu dựa trên kết quả unittest được ghi nhận ngày 17/12/2026.

| Nhóm | Windows đạt | Windows bỏ qua | Linux đạt |
|---|---:|---:|---:|
| Sprint 1 · Quét, tìm và mở | 14 | 1 | 15 |
| Sprint 2 · Tìm trong nội dung | 9 | 0 | 9 |
| Sprint 3 · Theo dõi thay đổi | 10 | 0 | 10 |
| **Tổng** | **33** | **1** | **34** |

Windows hoàn tất trong 8,664 giây, không ghi nhận thất bại hoặc lỗi. Linux chạy trên bản mã đóng gói Sprint 3. Các ca mở ứng dụng dùng mô phỏng. Ca test_real_observer dùng sự kiện hệ thống tệp thật trên thư mục tạm.

## Trường hợp còn cần kiểm tra

Windows báo WinError 1314 khi thiết lập liên kết tượng trưng. Ca test_links_and_replaced_folder đã bỏ qua nên lần chạy này chưa xác minh hành vi khi thư mục bị thay bằng liên kết dẫn ra ngoài phạm vi trên Windows. Có thể chạy lại trong môi trường Windows đã có quyền tạo liên kết.

```powershell
python -m unittest discover -s tests/unit -p "test_sprint1.py" -k test_links_and_replaced_folder -v
```

Ca mất kết nối dùng thư mục tạm. Chưa kiểm tra rút ổ đĩa vật lý. SQLite lưu toàn văn cục bộ của TXT và Markdown. Chỉ chọn các thư mục muốn lập chỉ mục.
