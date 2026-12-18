# SmartFile — Lịch sử thay đổi

## [0.2.0]

### Bổ sung

- Tìm trong PDF có lớp chữ và văn bản, bảng của DOCX. Khi không trích xuất được nội dung, vẫn có thể tìm theo tên và đường dẫn.
- Gắn nhiều nhãn cho tệp, tìm theo giao các nhãn, thống kê và liên kết lại nhãn khi đường dẫn đổi.
- Lọc theo loại tệp, dung lượng và ngày sửa. Sắp xếp theo mức khớp, tên, dung lượng hoặc thời gian. Hỗ trợ giới hạn kết quả và hiển thị chi tiết.

### Nâng cấp từ 0.1.0

Dừng watch, cài thư viện trong `requirements-documents.txt` và quét lại thư mục cần tìm. Giữ nguyên chỉ mục hiện có. Xem [hướng dẫn](README.md) và [báo cáo kiểm thử](docs/reports/RELEASE_v0.2.0.md).

## [0.1.0]

### Chức năng

- Quét cây thư mục, xem trước danh sách và lập chỉ mục SQLite theo đường dẫn.
- Tìm kiếm tiếng Việt trong tên, đường dẫn và nội dung TXT hoặc Markdown UTF-8. Hiển thị đoạn trích và mở tệp hoặc thư mục chứa tệp từ mã kết quả.
- Tự cập nhật khi tạo, sửa, đổi tên, di chuyển hoặc xóa tệp trong khi lệnh watch hoạt động. Thử kết nối lại nếu thư mục tạm mất kết nối.

### Giới hạn

- Chỉ một thư mục gốc đang được chọn. Nội dung đã lập chỉ mục được lưu cục bộ dưới dạng văn bản đọc được.
- Chưa tìm trong nội dung PDF hay Word. Tìm kiếm ngữ nghĩa và hỏi đáp AI chưa có trong CLI.
- [Kết quả kiểm thử và giới hạn xác minh trên Windows](docs/reports/RELEASE_v0.1.0.md).
