# SmartFile v1.0.0 · Windows AI

SmartFile giúp bạn quản lý tài liệu cá nhân trên Windows, tìm theo tên, nội dung, nhãn hoặc ý nghĩa và hỏi đáp dựa trên các đoạn trích.

## Cài đặt

1. Tải tệp SmartFile-1.0.0-AI-Setup.exe và tất cả tệp .bin cùng phiên bản vào một thư mục.
2. Đóng SmartFile, sao lưu dữ liệu và cài đặt của bạn trước khi nâng cấp. Chạy Setup.exe rồi mở SmartFile AI từ Start.
3. Chọn thư mục tài liệu và quét. Bạn có thể tìm theo từ khóa mà chưa cần mô hình AI.

## Dùng AI tại máy

Trọng số được lưu riêng. Mở **Cài đặt → Giới thiệu và mô hình → Chọn thư mục mô hình**. Chọn thư mục cha chứa hai thư mục cache Hugging Face sau rồi khởi động lại.

- `models--Qwen--Qwen2.5-0.5B-Instruct` dùng cho chat và sinh văn bản.
- `models--intfloat--multilingual-e5-small` dùng cho tìm kiếm theo nghĩa.

Nhấn **Cập nhật vector** trước khi tìm theo nghĩa hoặc hỏi tài liệu. Đối chiếu câu trả lời và bản tóm tắt với nguồn. Xem trước các đề xuất trước khi di chuyển tệp.

## Phạm vi xác nhận

Bản RC1 đã chạy trên Windows 11, dùng Qwen trên CUDA và mở được từ thư mục cài đặt. Bản 1.0.0 giữ bản sửa đóng gói dữ liệu kernels. Chưa thực hiện QA Round 4, chưa xác nhận nâng cấp và gỡ cài đặt trên máy sạch. Bộ cài chưa ký số.
