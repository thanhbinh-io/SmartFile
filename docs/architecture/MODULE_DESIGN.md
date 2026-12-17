# SmartFile V0.1 — Trách nhiệm mô-đun

Các đường dẫn dưới đây là đề xuất bên trong `src/smartfile/`. Tạo từng tệp khi triển khai Sprint tương ứng.

| Tệp | Trách nhiệm | Đầu ra chính |
|---|---|---|
| cli.py | Nhận tham số, hiển thị kết quả và thông báo lỗi | Danh sách có mã, đường dẫn, đoạn trích nếu có |
| service.py | Điều phối chọn gốc, quét, tìm và mở | ScanReport hoặc danh sách SearchHit |
| scanner.py | Duyệt cây, ghi nhận nhánh lỗi, tránh liên kết và thư mục nội bộ | Danh sách tệp và vùng đã duyệt |
| paths.py | Xác thực vị trí thật và tạo khóa tìm Unicode | Đường dẫn hợp lệ hoặc lỗi phạm vi |
| repository.py | Quản lý SQLite, giao dịch và truy vấn theo gốc | Bản ghi tệp, kết quả đối chiếu |
| search.py | Chuẩn hóa truy vấn, chọn hạng và tạo đoạn trích | SearchHit theo thứ tự ưu tiên |
| opener.py | Kiểm tra lần cuối và gọi chức năng mở của Windows | Mở thành công hoặc lỗi có hướng xử lý |
| reader.py | Đọc TXT và Markdown UTF-8 từ Sprint 2 | Nội dung hoặc trạng thái lỗi |
| watcher.py | Chuyển sự kiện sang hàng đợi từ Sprint 3 | Đường dẫn cần đối chiếu |

## Giao tiếp giữa các mô-đun

- ScanReport gồm số tệp đã thấy, số lỗi đọc, thư mục chưa duyệt được và trạng thái hoàn tất.
- SearchHit gồm mã lựa chọn của phiên tìm kiếm, đường dẫn đầy đủ, loại khớp, đoạn trích tùy chọn và trạng thái đọc.
- Luồng mở dùng đường dẫn gắn với kết quả đã chọn. Kiểm tra lại gốc, đích và sự tồn tại. Nếu lựa chọn đã cũ, yêu cầu tìm lại. Không tự thay bằng kết quả có cùng tên hoặc số thứ tự.
- Chỉ repository.py ghi SQLite. Watcher đưa sự kiện vào hàng đợi. Sau lượt quét, điều phối kiểm tra lại các đường dẫn đã nhận sự kiện trong thời gian quét.

## Thứ tự bắt đầu Sprint 1

1. Viết kiểm thử cây thư mục mẫu với hai tệp cùng tên. Dùng thư mục tạm và SQLite tạm.
2. Làm paths, scanner và repository. Kiểm tra quét lặp lại và đường dẫn ngoài phạm vi.
3. Làm search, service và CLI. Tìm theo tên trước, rồi theo đường dẫn.
4. Làm opener. Kiểm thử bằng hàm giả, sau đó kiểm tra mở tài liệu thật trên Windows bằng bộ mẫu.

Xem [luồng nghiệm thu](DATA_FLOW.md).
