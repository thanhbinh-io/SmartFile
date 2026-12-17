# SmartFile V0.1 — Lựa chọn công nghệ

Các lựa chọn dưới đây là đề xuất triển khai. Chưa cần cài thêm thư viện để duyệt thiết kế.

| Nhu cầu | Đề xuất | Lý do và giới hạn |
|---|---|---|
| Chạy cục bộ | Python 3.12.10 trong .venv | Dùng môi trường đã có. Lệnh tìm kiếm không tải PyTorch hay mô hình. |
| Giao diện Sprint 1 | argparse | Thử quy trình ngay trong PowerShell. Tách phần hiển thị khỏi nghiệp vụ để có thể thêm giao diện đồ họa sau. |
| Quét thư mục | pathlib và os.scandir | Xử lý lỗi theo từng thư mục. Bỏ qua liên kết tượng trưng và junction ở V0.1, kể cả liên kết nội bộ, để đơn giản hóa kiểm soát phạm vi. |
| Chỉ mục cục bộ | sqlite3 | Lưu trên đĩa, hỗ trợ giao dịch. Một đầu ghi, truy vấn theo thư mục đang dùng. |
| So khớp | unicodedata.normalize và str.casefold | Chuẩn hóa NFC cho chuỗi so sánh, giữ dấu tiếng Việt. Mặc định tìm chuỗi con theo nghĩa đen. |
| Mở tài liệu | os.startfile trên Windows | Kiểm tra đích trước khi mở. Với tệp thực thi, lối tắt hoặc loại chưa hỗ trợ, chỉ mở thư mục chứa tệp và thông báo lý do. |
| Theo dõi ở Sprint 3 | watchdog | Đánh giá lại nguyên mẫu scripts/file_watcher.py. Quét lại để khôi phục sự kiện bị bỏ sót. |
| Kiểm thử | pytest và tmp_path | Tạo cây tệp tạm cho mỗi ca. Thay hàm mở tệp bằng hàm giả trong kiểm thử tự động. |

## Khi nào cần xem lại lựa chọn

- Tìm chuỗi con có thể phải duyệt toàn bộ dữ liệu của thư mục. Đo trên tập đại diện trước khi cân nhắc SQLite FTS5. Nếu đổi, kiểm tra lại tìm chuỗi con, cụm từ và dấu tiếng Việt.
- Khi thêm giao diện, dùng lại các thao tác quét, tìm và mở ở tầng điều phối. Chỉ chọn nền tảng giao diện sau khi thử quy trình với người dùng.
- Nếu cần tìm theo nghĩa, đo tỷ lệ tài liệu đúng trong Top-5 so với tìm theo từ khóa trước khi bổ sung kho vector.

Xem [kiến trúc tổng thể](SYSTEM_ARCHITECTURE.md).
