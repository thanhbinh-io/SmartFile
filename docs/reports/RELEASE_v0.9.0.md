# SmartFile v0.9.0 — Không gian làm việc trên desktop

## Dùng thử

1. Chạy `python scripts/smartfile_gui.py`. Nếu thư viện đã có chỉ mục, Tổng quan đọc toàn bộ thư viện đang chọn. Khi chưa có chỉ mục, chọn thư mục để quét.
2. Nhấn Ctrl+K, nhập một phần tên và nhấn Enter. Bấm ☆ để đánh dấu tệp. Mở Yêu thích và kiểm tra đường dẫn.
3. Nhấp đúp tệp được hỗ trợ rồi kiểm tra Mở gần đây. Trên Windows, lịch sử ghi nhận lúc hệ thống tiếp nhận yêu cầu mở. Ứng dụng ngoài có thể vẫn gặp lỗi khi đọc tài liệu.
4. Thử Ctrl+F, nhập truy vấn và nhấn Enter. Mở Lịch sử tìm kiếm để chạy lại. Thao tác này giữ chế độ tìm và bỏ bộ lọc trước đó.
5. Trong Cài đặt, chọn Tối và cpu, nhấn Lưu cài đặt rồi mở Trợ lý AI. Khởi động lại để kiểm tra thiết lập đã được lưu.
6. Có thể chuyển về auto để SmartFile chọn thiết bị. Cấu hình áp dụng cho trợ lý, tìm theo nghĩa và xây dựng vector trong GUI. CLI giữ tùy chọn riêng.

## Cách đọc dữ liệu

- F5 đọc lại chỉ mục. Nhấn Quét lại sau khi thay đổi tài liệu ngoài ứng dụng. Biểu đồ hiển thị tối đa bốn đuôi tệp phổ biến và nhóm Khác. Thống kê dùng kích thước tệp trong chỉ mục.
- Tìm nhanh hiển thị tối đa 20 đường dẫn. Danh sách thư viện hiện tối đa 200 kết quả mỗi truy vấn. Với thư viện lớn, lọc thêm để thu hẹp kết quả.
- Lịch sử bật mặc định, lưu tại máy tối đa 50 tệp đã mở và 30 truy vấn gần nhất theo thư viện. Tắt ghi lịch sử không xóa dữ liệu cũ. Nút xóa lịch sử giữ nguyên yêu thích và lịch sử di chuyển.
- Cấu hình chung nằm trong desktop.sqlite3, yêu thích và lịch sử nằm trong index.sqlite3 tại `%LOCALAPPDATA%\SmartFile`. Các đánh dấu theo mã tệp đi cùng thao tác chuyển trong ứng dụng. Nếu xóa chỉ mục hoặc xóa tệp khỏi chỉ mục, đánh dấu liên quan có thể mất. Đóng ứng dụng trước khi sao lưu.
- RAM và tải GPU là số liệu toàn hệ thống. VRAM là bộ nhớ sử dụng trên GPU NVIDIA số 0. Đọc nền khoảng 4 giây mỗi lần khi có số liệu. Dấu — biểu thị không đọc được. Tổng quan và tìm từ khóa không cần nạp mô hình.

## Kiểm thử

18 ca mới kiểm tra thống kê trên hơn 200 tệp, chuyển và hoàn tác có đánh dấu, lọc theo thư viện, giới hạn lịch sử, quyền riêng tư, cấu hình, truyền thiết bị AI và cách xử lý dữ liệu GPU. Kiểm tra trên Linux, mô phỏng mở tệp Windows và dữ liệu nvidia-smi. Đã thử giao diện Tk sáng và tối, đổi cấu hình, mở lại ứng dụng, tìm nhanh và lịch sử. Cần đối chiếu số liệu trên GPU thật và kiểm tra độ co giãn giao diện trên Windows.
