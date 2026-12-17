# SmartFile V0.1 — Kiến trúc hệ thống

Đề xuất ngày 17/12/2026 · [Yêu cầu](../requirements/SRS.md) · [Kế hoạch Sprint](../requirements/PRODUCT_BACKLOG.md)

## Quyết định đề xuất

Dùng kiến trúc nguyên khối theo mô-đun (Modular Monolith). Người dùng chạy một ứng dụng Python trên Windows. Bên trong, các mô-đun quét tệp, tìm kiếm và mở tài liệu có trách nhiệm riêng. SQLite lưu chỉ mục giữa các lần chạy. Người dùng có thể tìm tài liệu khi máy ngắt mạng và GPU đang bận.

Một người dùng, một máy và một thư mục đang hoạt động là phạm vi đủ cho V0.1. Ưu điểm là chỉ cần chạy một chương trình và có thể kiểm thử từng chức năng riêng. Đổi lại, tác vụ quét dài có thể giữ ứng dụng bận. Ở Sprint 3, hàng đợi sự kiện và một luồng ghi chỉ mục giúp tránh hai tác vụ cập nhật cùng lúc.

## Thành phần và hướng gọi

```mermaid
flowchart TD
    CLI["Dòng lệnh"] --> APP["Điều phối"]
    WATCH["Theo dõi thay đổi"] --> QUEUE["Hàng đợi"]
    QUEUE --> APP
    APP --> SCAN["Quét và đọc tệp"]
    APP --> SEARCH["Tìm kiếm"]
    APP --> OPEN["Mở tài liệu"]
    SCAN --> FS["Thư mục đã chọn"]
    OPEN --> FS
    APP --> REPO["Kho chỉ mục"]
    SEARCH --> REPO
    REPO --> DB[("SQLite")]
```

Watcher và hàng đợi thuộc Sprint 3. Trên sơ đồ, mũi tên biểu thị thành phần gọi hoặc chuyển việc cho thành phần đích.

## Ba nguyên tắc cần giữ

1. **Giữ nguyên bản gốc.** Ứng dụng chỉ đọc và mở tài liệu. Hai tệp cùng tên ở hai thư mục khác nhau luôn có hai kết quả riêng.
2. **Giới hạn phạm vi.** Chỉ truy vấn thư mục đang chọn. Kiểm tra lại đường dẫn thực trước khi đọc hoặc mở. Nếu mất quyền truy cập, báo lỗi và giữ chỉ mục để đối chiếu.
3. **Xử lý tại máy.** Chỉ mục có thể chứa nội dung riêng tư. Lưu ngoài Git và ngoài phạm vi quét. Không cần kết nối tới dịch vụ AI.

## Mốc nghiệm thu

| Sprint | Hành vi phải trình diễn | Truy vết |
|---|---|---|
| 1 | Quét hai lần, tìm hai bản Scrum.md, mở đúng từng bản | US-01, US-02, US-04 |
| 2 | Tìm trong TXT và Markdown, xử lý tệp lỗi, quét lại khi mở ứng dụng | US-03, US-08, US-07 |
| 3 | Cập nhật khi tệp đổi và phục hồi khi ổ ngoài kết nối lại | US-09, US-05, US-06 |

Các mô-đun embeddings, retrieval và rag hiện được giữ cho giai đoạn sau. Khi thêm hỏi đáp, cần thử lại trường hợp Notebook 03 nhầm Python thành cơ sở dữ liệu. Nếu thiếu bằng chứng, hệ thống phải báo thiếu thông tin.

## Tài liệu thiết kế

- [Lựa chọn công nghệ](TECH_STACK.md)
- [Thiết kế dữ liệu](DATABASE_DESIGN.md)
- [Trách nhiệm mô-đun](MODULE_DESIGN.md)
- [Luồng xử lý và kiểm thử](DATA_FLOW.md)
