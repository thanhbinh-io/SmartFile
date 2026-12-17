# SmartFile — Product Backlog V0.1

Dự thảo · 16/12/2026 · [Yêu cầu](SRS.md) · [User Stories](USER_STORIES.md) · [Ca sử dụng](USE_CASES.md)

**Mục tiêu** — Tìm và mở đúng bản gốc trên Windows theo tên, đường dẫn hoặc nội dung, kể cả sau khi người dùng sắp xếp lại tài liệu trong File Explorer.

## Thứ tự triển khai đề xuất

Đọc bảng từ trên xuống. Cả chín mục thuộc phạm vi V0.1. Sprint là nhóm công việc dự kiến, chưa ấn định thời lượng. Cột phụ thuộc liệt kê những mục cần có để nghiệm thu đầu cuối. Trạng thái ban đầu là chờ đánh giá, kể cả khi đã có mã nguyên mẫu.

| Thứ tự | Sprint | Story | Công việc | Phụ thuộc | Kết quả cần kiểm tra |
|---|---|---|---|---|---|
| 1 | 1 | US-01 | Chọn thư mục, quét đệ quy và lập chỉ mục theo đường dẫn | — | Quét hai lần vẫn có ba tệp mẫu. Liên kết ra ngoài bị bỏ qua. |
| 2 | 1 | US-02 | Tìm không phân biệt hoa thường, ưu tiên tên trước đường dẫn | US-01 | Tìm `scrum.md` thấy hai bản. Tìm `TUAN3` thấy một bản. |
| 3 | 1 | US-04 | Hiển thị đường dẫn và mở tệp hoặc thư mục chứa nó | US-02 | Mở đúng từng bản. Nếu tệp mất, báo lỗi và cho phép quét lại. |
| 4 | 2 | US-03 | Đọc TXT, Markdown UTF-8 và hiển thị đoạn trích | US-02 | Tìm `Agile` thấy bài thực tập. Xếp kết quả theo tên, đường dẫn rồi nội dung. |
| 5 | 2 | US-08 | Xử lý riêng lỗi đọc từng tệp | US-03 | Tệp lỗi vẫn tìm được theo tên. Các tệp khác vẫn được lập chỉ mục. |
| 6 | 2 | US-07 | Đối chiếu chỉ mục khi quét lại thủ công | US-01, US-03 | Phát hiện tệp thêm, sửa, xóa trong lúc ứng dụng tắt. |
| 7 | 3 | US-09 | Phân biệt thư mục trống và thư mục mất kết nối | US-07 | Giữ chỉ mục khi mất kết nối. Quét lại sau khi kết nối không tạo bản trùng. |
| 8 | 3 | US-05 | Tự cập nhật khi thêm hoặc sửa tệp | US-03, US-08 | Cụm từ mới tìm được, nội dung cũ hết hiệu lực sau khi xử lý sự kiện. |
| 9 | 3 | US-06 | Đồng bộ đổi tên, chuyển và xóa tệp | US-05, US-09 | Chỉ còn đường dẫn hiện tại. Tệp đã xóa không còn trong kết quả. |

## Kịch bản trình diễn cuối Sprint

Dùng bộ dữ liệu giả tại mục 4 của SRS. Khôi phục bộ mẫu trước mỗi lượt trình diễn.

### Sprint 1 — Tìm đúng bản gốc

1. Chuẩn bị ba tệp mẫu trong thư mục tạm và một liên kết đến thư mục ngoài phạm vi.
2. Chọn thư mục, quét hai lần và kiểm tra số đường dẫn duy nhất.
3. Tìm `scrum.md`, mở từng kết quả và đối chiếu nội dung. Tìm `TUAN3` và mở thư mục chứa tệp.
4. Di chuyển một tệp mẫu sau khi có kết quả. Kiểm tra cảnh báo khi mở đường dẫn cũ.

### Sprint 2 — Tìm theo nội dung và khôi phục chỉ mục

1. Tìm cụm `tuần thực tập` và kiểm tra dấu tiếng Việt trong đoạn trích.
2. Mô phỏng lỗi đọc một tệp. Kiểm tra khả năng tìm theo tên và số tệp lỗi.
3. Thay đổi bộ mẫu khi ứng dụng tắt, sau đó quét lại. So sánh kết quả với cây thư mục thực tế.

### Sprint 3 — Giữ kết quả đồng bộ

1. Đánh giá khả năng tái sử dụng nguyên mẫu `scripts/file_watcher.py` trên thư mục thử nghiệm.
2. Thêm, sửa, đổi tên, chuyển rồi xóa một tệp mẫu khi ứng dụng mở. Kiểm tra từng bước mà không quét lại thủ công.
3. Mô phỏng mất kết nối thư mục gốc rồi kết nối lại. Xác nhận chỉ mục không bị xóa nhầm.

## Điều kiện hoàn thành

- Đối chiếu từng mục với toàn bộ tiêu chí trong User Stories. Ghi lại kết quả mong đợi, thực tế và lỗi còn mở.
- Kiểm tra khi ngắt mạng và chưa nạp LLM. Thao tác quét và tìm không thay đổi bản gốc.
- Chỉ đưa dữ liệu kiểm thử giả vào Git. Giữ tài liệu cá nhân, chỉ mục và nhật ký chạy ở máy người dùng.
- Trước khi phát hành, ghi số lượng tệp, thời gian tìm kiếm và tỷ lệ truy vấn có tài liệu đúng trong năm kết quả đầu.

## Sau V0.1

Ưu tiên tiếp theo sẽ được xem xét sau khi thử ứng dụng trên tài liệu thực tế. Các hướng đã ghi nhận gồm đọc PDF và tài liệu văn phòng, gắn nhãn, tìm theo nghĩa, gợi ý cách sắp xếp có xác nhận và hỏi đáp có dẫn nguồn.
