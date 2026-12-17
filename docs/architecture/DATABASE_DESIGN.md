# SmartFile V0.1 — Thiết kế chỉ mục SQLite

Vị trí đề xuất trên Windows là `%LOCALAPPDATA%\SmartFile\index.sqlite3`. Loại thư mục dữ liệu ứng dụng khỏi phạm vi quét. Nếu người dùng chọn chính thư mục dữ liệu ứng dụng, yêu cầu chọn thư mục khác.

## Quan hệ

Một dòng trong `roots` đại diện cho một thư mục gốc. Mỗi gốc có nhiều dòng `files`. Chỉ một gốc được chọn tại một thời điểm. Khi đổi gốc, bỏ chọn gốc cũ và chọn gốc mới trong cùng giao dịch. Mọi truy vấn tìm và mở đều kiểm tra gốc đang chọn.

## Lược đồ đề xuất

```sql
PRAGMA foreign_keys = ON;
CREATE TABLE roots (
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL UNIQUE,
    active INTEGER NOT NULL DEFAULT 0 CHECK (active IN (0,1)),
    last_complete_scan TEXT
);
CREATE UNIQUE INDEX one_active_root ON roots(active) WHERE active = 1;

CREATE TABLE files (
    id INTEGER PRIMARY KEY,
    root_id INTEGER NOT NULL REFERENCES roots(id) ON DELETE CASCADE,
    relative_path TEXT NOT NULL,
    name_key TEXT NOT NULL,
    path_key TEXT NOT NULL,
    size_bytes INTEGER CHECK (size_bytes >= 0),
    modified_ns INTEGER,
    read_state TEXT NOT NULL DEFAULT 'metadata'
        CHECK (read_state IN ('metadata','ready','error')),
    body TEXT,
    body_key TEXT,
    UNIQUE (root_id, relative_path),
    CHECK ((read_state = 'ready' AND body IS NOT NULL AND body_key IS NOT NULL)
        OR (read_state <> 'ready' AND body IS NULL AND body_key IS NULL))
);
```

Kích hoạt khóa ngoại cho mỗi kết nối. Ghi thời điểm quét hoàn tất theo UTC. Dùng đường dẫn thực của thư mục gốc và đường dẫn tương đối theo tên gốc mà hệ thống tệp trả về. Tách khóa so sánh đã chuẩn hóa khỏi đường dẫn dùng để mở. Không dùng tên tệp làm định danh.

## Cập nhật

- Sprint 1 chỉ ghi metadata. Sprint 2 thêm nội dung UTF-8 và khóa tìm cho TXT, Markdown. Có thể tạo sẵn các cột tùy chọn từ đầu.
- Khi quét lặp lại, cập nhật hoặc thêm theo cặp root_id và relative_path. Khi đổi tên, xử lý đường dẫn mới và gỡ đường dẫn cũ trong một giao dịch sau khi xác minh.
- Khi đọc nội dung lỗi, giữ tên, đặt trạng thái error và xóa nội dung cũ trong chỉ mục để ngăn trả về đoạn trích lỗi thời.
- Chỉ loại bản ghi vắng mặt trong vùng đã duyệt thành công. Giữ dữ liệu của nhánh bị chặn. Nếu mất gốc, hủy lượt đối chiếu và giữ mốc quét thành công trước đó.
- Việc gỡ bản ghi SQLite chỉ tác động đến chỉ mục. Không thay đổi tệp trên ổ đĩa.

## Tìm kiếm

Truyền truy vấn bằng tham số ràng buộc. Dùng instr trên name_key, path_key và body_key theo thứ tự ưu tiên. Khi khớp nhiều trường, trả một dòng với hạng tốt nhất. Phân xử đồng hạng bằng path_key rồi relative_path. Lấy đoạn trích từ body gốc, lưu ý độ dài có thể thay đổi sau chuẩn hóa.

Chỉ mục chứa bản sao văn bản đọc được. Giới hạn truy cập theo tài khoản Windows, loại khỏi Git và không đưa nội dung vào nhật ký. Nếu thêm nhãn thủ công ở phiên bản sau, cần tách chúng khỏi phần chỉ mục có thể tạo lại.
