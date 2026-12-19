# Sprint 20 — Gợi ý tên tệp và thư mục lưu trữ

Người dùng có thể xem một tên gợi ý và tối đa ba thư mục trong cấu trúc đã lưu ở Sprint 19. Tệp gốc giữ nguyên tên, nội dung và vị trí. Chưa hỗ trợ áp dụng hay hoàn tác thao tác di chuyển.

## Cách thử

1. Chọn thư mục SmartFileDemo và quét lại sau khi thêm tài liệu.
2. Kiểm tra các đường dẫn và mô tả trong Cấu trúc lưu trữ. Lưu cấu trúc nếu còn ở bản nháp.
3. Chọn một tệp trong thư viện, mở Trợ lý AI → Gợi ý lưu trữ → Đề xuất.
4. Đối chiếu lý do với bản gốc. Chọn Chỉ dùng quy tắc nếu muốn chạy khi không có mô hình.

## Cách tính

Qwen hỗ trợ nhận diện từ khóa. Tên gợi ý dựa trên dữ kiện có trong văn bản và giữ đuôi tệp. E5 mã hóa nội dung đại diện và mô tả thư mục trong bộ nhớ, không cần xây lại chỉ mục vector. Điểm xếp hạng kết hợp 55% độ tương đồng cosine với 45% điểm khớp loại tài liệu, tên và mô tả thư mục. Chế độ quy tắc chỉ dùng phần khớp văn bản. Điểm dùng để so sánh các lựa chọn trong cùng một lần chạy, không biểu thị xác suất đúng.

## Kiểm chứng

Chạy bộ kiểm thử bằng `python -m unittest discover -s tests/unit -p "test_sprint*.py"`. Trên Linux, 226 kiểm thử đạt. Chạy thêm giao diện Tk với Qwen và E5 trên CPU, dùng bản sao hai tài liệu Sprint 4 trong cây mẫu gồm năm thư mục đích.

| Tệp mẫu | Tên gợi ý | Thư mục đứng đầu | Điểm |
| --- | --- | --- | --- |
| document001.pdf | Bao_cao_tuan_03.pdf | Thực tập/Báo cáo tuần | 0.867 |
| document002.docx | Bien_ban_hop_nhom.docx | Thực tập/Biên bản họp | 0.851 |

Đường dẫn, nội dung và thời gian sửa hai tệp giữ nguyên sau khi xem gợi ý. Hai mẫu chỉ kiểm tra luồng sử dụng. Kết quả có thể thay đổi theo mô tả thư mục và nội dung trích xuất. Chưa kiểm thử trên Windows hoặc CUDA.
