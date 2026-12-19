# SmartFile v0.8.0 — Quản lý tài liệu trùng lặp

## Dùng thử

Chạy `python scripts/duplicate_demo.py --activate` để tạo sáu tệp mẫu và chọn thư viện tạm cho GUI cùng CLI. Dừng watch cũ trước khi đổi thư viện. Chạy `python scripts/smartfile_gui.py`, chọn **Tệp trùng**. Ở ngưỡng 65%, bộ mẫu có hai nhóm trùng và một cặp gần giống. Dùng **Chọn thư mục** để quay về thư viện cũ.

## Phạm vi và cách đọc kết quả

- Kiểm tra toàn bộ chỉ mục của thư viện đang hoạt động. Sau thay đổi bên ngoài, nhấn **Quét lại** ở cửa sổ chính trước khi kiểm tra. Tệp rỗng được loại ra. Các đường dẫn cùng định danh tệp vật lý chỉ được tính một lần.
- Nhóm theo số byte rồi so sánh SHA-256. Dung lượng bản dư bằng tổng kích thước các bản ngoài một tệp mỗi nhóm. Việc di chuyển vẫn giữ tất cả dữ liệu trên đĩa. Các bản đã chuyển vẫn xuất hiện khi kiểm tra lại.
- Chế độ gần giống dùng hệ số Jaccard trên tập cụm ba từ liên tiếp. Chỉ xét tối đa 200 văn bản đại diện theo đường dẫn, ít nhất 10 từ, tối đa 2.000 từ trong 20.000 ký tự chuẩn hóa đầu tiên. Có thể bỏ sót khác biệt cuối tài liệu. Điểm 100% ở đây vẫn có thể khác định dạng, hình ảnh hay nội dung. Chỉ đối chiếu, không chuyển từ danh sách này.
- Báo cáo CSV chứa đường dẫn tương đối. Chọn tên mới và lưu ngoài thư viện nếu muốn tránh lập chỉ mục báo cáo.

## Chuyển bản sao

Dùng Ctrl và nhấp chọn tối đa 10 tệp trùng. Luôn để lại một tệp mỗi nhóm. Chọn thư mục đã lưu và tạo trong **Cấu trúc lưu trữ**, rồi nhấn **Xem lại và chuyển**. Kiểm tra từng đường dẫn trước khi xác nhận. Chương trình kiểm tra lại bản giữ, dùng cơ chế chuyển của v0.7.0 và giữ nhãn. Khi gặp lỗi, các tệp đã chuyển vẫn ở đích. Hoàn tác từng tệp theo thứ tự ngược trong **Trợ lý AI → Lịch sử di chuyển**. Không xóa tự động.

## Kiểm thử

13 ca mới gồm phân biệt tệp cùng dung lượng, thay đổi sau quét, bảo vệ bản giữ, trùng tên, CSV và hoàn tác nhiều tệp có nhãn. Đã thử trên Linux với Tk, phản hồi xác nhận mô phỏng và thư viện tạm. Bộ kiểm thử có 251 ca, 240 đạt, 11 bỏ qua do thiếu thư viện AI. Chưa kiểm thử trên Windows.
