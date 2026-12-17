# SmartFile — Ca sử dụng V0.1

Dự thảo · 16/12/2026 · [SRS](SRS.md) · [User Stories](USER_STORIES.md) · [Product Backlog](PRODUCT_BACKLOG.md)

Người dùng làm việc trên Windows. SmartFile lập chỉ mục cục bộ và đọc bản gốc trong phạm vi người dùng chọn. Các thay đổi tệp do người dùng thực hiện trong File Explorer hoặc ứng dụng soạn thảo. Tất cả luồng dưới đây phải hoạt động khi ngắt mạng.

## UC-01 · Chọn thư mục và quét lần đầu

**Liên kết** — US-01, US-08 · FR-01, FR-06

**Điều kiện đầu** — Người dùng có một thư mục tài liệu trên máy.

1. Người dùng chọn thư mục gốc và bắt đầu quét.
2. SmartFile duyệt các thư mục con, bỏ qua liên kết dẫn ra ngoài phạm vi và ghi nhận từng đường dẫn duy nhất.
3. Hệ thống đọc nội dung TXT và Markdown UTF-8, sau đó báo số tệp đã ghi nhận và số tệp đọc lỗi.

**Ngoại lệ** — Nếu người dùng hủy chọn, giữ nguyên phạm vi cũ. Nếu chỉ đọc được tên một tệp, giữ đường dẫn, đánh dấu lỗi đọc và tiếp tục. Nếu không truy cập được thư mục gốc, áp dụng UC-05.

**Kết quả** — Người dùng có thể tìm tài liệu. Lặp lại lượt quét không nhân đôi kết quả.

## UC-02 · Tìm tài liệu theo tên, đường dẫn hoặc nội dung

**Liên kết** — US-02, US-03, US-08 · FR-02, FR-03, FR-06

**Điều kiện đầu** — Thư mục đã có chỉ mục.

1. Người dùng nhập từ khóa hoặc cụm từ, chẳng hạn `Agile`.
2. Hệ thống đối chiếu tên, đường dẫn và nội dung đã đọc được. Tìm tên và đường dẫn không phân biệt hoa thường.
3. Hệ thống hiển thị mỗi đường dẫn một lần theo mức khớp cao nhất. Khớp tên đứng trước khớp đường dẫn, sau cùng là khớp nội dung.
4. Người dùng xem tên, đường dẫn đầy đủ và đoạn trích nếu nội dung khớp, sau đó có thể chuyển sang UC-03.

**Ngoại lệ** — Nếu không khớp, hiển thị trạng thái không có kết quả và cho phép sửa truy vấn. Với tệp lỗi đọc, vẫn hiển thị khi khớp tên kèm trạng thái chưa đọc được nội dung.

**Kết quả** — Người dùng có thể phân biệt hai tệp trùng tên bằng vị trí và ngữ cảnh.

## UC-03 · Mở tệp hoặc thư mục chứa tệp

**Liên kết** — US-04 · FR-04

**Điều kiện đầu** — Người dùng đã chọn một kết quả.

1. Người dùng chọn mở bản gốc hoặc mở thư mục chứa tệp.
2. Hệ thống kiểm tra lại đường dẫn đã chọn và phạm vi truy cập.
3. Hệ thống mở đúng tệp bằng ứng dụng mặc định hoặc mở thư mục trong File Explorer.

**Ngoại lệ** — Nếu đường dẫn không còn hợp lệ, báo lỗi và cho phép quét lại theo UC-05. Không tự thay bằng tệp cùng tên ở vị trí khác.

**Kết quả** — Người dùng mở đúng tài liệu hoặc biết vì sao không mở được.

## UC-04 · Tự cập nhật khi tài liệu thay đổi

**Liên kết** — US-05, US-06 · FR-05

**Điều kiện đầu** — Ứng dụng đang theo dõi thư mục đã chọn.

1. Người dùng tạo, sửa, đổi tên, chuyển hoặc xóa tệp.
2. Khi nhận sự kiện, SmartFile đối chiếu trạng thái hiện tại của tệp.
3. Với tệp thêm hoặc sửa, cập nhật thông tin và nội dung hỗ trợ tìm kiếm. Với tệp đổi tên hoặc chuyển trong phạm vi, thay đường dẫn cũ bằng đường dẫn mới.
4. Với tệp đã xóa hoặc chuyển ra ngoài phạm vi, gỡ kết quả cũ sau khi xác nhận thư mục gốc vẫn truy cập được.

**Ngoại lệ** — Nếu tệp đang bị khóa, giữ tên và báo trạng thái chưa đọc được nội dung mới. Nếu mất kết nối thư mục gốc hoặc bỏ sót sự kiện, chuyển sang UC-05.

**Kết quả** — Lần tìm tiếp theo sau khi xử lý sự kiện phản ánh trạng thái mới và không có bản ghi trùng.

## UC-05 · Quét lại và khôi phục sau gián đoạn

**Liên kết** — US-07, US-09 · FR-01, FR-05, FR-06

**Điều kiện đầu** — Đã có chỉ mục của thư mục được chọn.

1. Người dùng mở lại ứng dụng hoặc kết nối lại ổ đĩa rồi chọn quét lại.
2. Hệ thống xác minh quyền truy cập thư mục gốc trước khi đối chiếu.
3. Hệ thống cập nhật tệp mới và tệp đã sửa, gỡ đường dẫn được xác nhận đã mất, sau đó báo kết quả.
4. Người dùng tìm lại để kiểm tra các thay đổi.

**Ngoại lệ** — Khi thư mục gốc không truy cập được, báo lỗi và giữ chỉ mục cũ. Khi chỉ một thư mục con bị lỗi, giữ các mục chưa thể đối chiếu trong nhánh đó và báo quét chưa đầy đủ.

**Kết quả** — Lượt quét thành công khôi phục các thay đổi bị bỏ sót. Lượt quét lỗi không xóa nhầm hàng loạt bản ghi.
