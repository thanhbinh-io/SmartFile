# Sprint 21 — Di chuyển, đổi tên và hoàn tác

## Quy trình thử trên bản sao

1. Trong SmartFileDemo, chọn document001.pdf rồi mở Trợ lý AI → Gợi ý lưu trữ → Đề xuất.
2. Chọn nơi lưu, chọn Thực tập/Báo cáo tuần và kiểm tra Bao_cao_tuan_03.pdf. Có thể sửa tên trước khi bấm Xem lại.
3. Từ chối lần đầu và kiểm tra tệp chưa di chuyển. Bấm Xem lại, kiểm tra cả hai đường dẫn rồi xác nhận.
4. Kiểm tra tên mới, nội dung và nhãn trong thư viện. Mở Trợ lý AI → Lịch sử di chuyển → Hoàn tác lần gần nhất. Xác nhận để trả tệp về đường dẫn cũ.
5. Thử lại với document002.docx và Thực tập/Biên bản họp.

## Thiết kế

Chỉ chọn thư mục đã lưu và đã tạo trong thư viện đang hoạt động. Tên mới phải giữ phần mở rộng. Hệ thống kiểm tra đường dẫn, nhãn còn sót ở đích, thông tin tệp và dấu vân tay SHA-256. Windows dùng os.rename, Linux dùng renameat2 với RENAME_NOREPLACE. Không sao chép qua ổ đĩa khác.

Giữ mã tệp để bảo toàn liên kết đến chỉ mục vector. Cập nhật khóa tìm kiếm, nhãn và lịch sử trong giao dịch SQLite. Lịch sử theo từng thư viện, thời gian UTC, hoàn tác từ mới đến cũ. Việc hoàn tác bị chặn khi tệp đã sửa, đích có dữ liệu, mất thư mục cũ hoặc mã tệp thay đổi.

## Kiểm chứng và giới hạn

12 kiểm thử Sprint 21 với thư viện tạm. Kiểm tra thêm giao diện Tk trên Linux bằng bản sao PDF, chế độ quy tắc, với phản hồi hộp thoại được mô phỏng. Đã thử hủy, chuyển và hoàn tác với nhãn FPT. Chưa thử trực tiếp trên Windows.

Giao dịch SQLite và đổi tên trên hệ thống tệp không thể cam kết đồng thời. Nếu bước kiểm tra sau khi chuyển hoặc lưu SQLite gặp lỗi, chương trình thử chuyển ngược mà không ghi đè. Nếu tiến trình bị tắt đột ngột, kiểm tra cả hai đường dẫn, quét lại thư viện và kiểm tra nhãn thiếu trước khi tiếp tục. Lịch sử nằm trong index.sqlite3 và mất khi xóa cơ sở dữ liệu này. Không sửa đồng thời thư mục hay tệp từ ứng dụng khác trong lúc chuyển.
