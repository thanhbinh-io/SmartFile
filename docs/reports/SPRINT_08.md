# Sprint 8 · Chia đoạn và lưu vector cục bộ

## Mục tiêu

Tính vector E5 cho nội dung đã quét, rồi dùng lại khi người dùng chạy chương trình lần sau. Sprint 8 chỉ tạo và kiểm tra kho vector. Lệnh `search` vẫn tìm theo từ khóa và bộ lọc. Truy vấn ngữ nghĩa trên kho này dành cho Sprint 9.

## Chạy thử với bộ mẫu PDF và DOCX

Dùng PowerShell trong thư mục gốc SmartFile với môi trường Python của Sprint 7. Các lệnh vector không tải mô hình qua mạng. Nếu chưa có E5, chạy `python scripts/embedding_demo.py --download` một lần.

Lệnh scan sẽ chọn thư mục mẫu làm phạm vi hiện tại. Dừng watch trước khi đổi phạm vi. Để dùng thư mục đã quét sẵn, bỏ qua dòng scan.

```powershell
python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4
python scripts/smartfile_cli.py vector status
python scripts/smartfile_cli.py vector build
python scripts/smartfile_cli.py vector build
python scripts/smartfile_cli.py search "phản hồi"
```

Dùng mã tệp từ kết quả search để xem tối đa 5 đoạn. Ví dụ nếu BaoCao.pdf có mã 19 thì chạy `python scripts/smartfile_cli.py vector show 19`. Mỗi đoạn hiển thị số token, số chiều và tối đa 180 ký tự. Dùng `vector build --device cpu` khi cần chạy trên CPU. Dùng `vector build --rebuild` nếu muốn tạo lại tất cả vector của thư mục đang chọn.

## Dữ liệu và cập nhật

- Kho dùng chung cơ sở dữ liệu `%LOCALAPPDATA%\SmartFile\index.sqlite3`. Lần đầu chạy build sẽ tạo hai bảng và một trigger. Tệp gốc và cơ sở dữ liệu nhãn được giữ nguyên.
- Chỉ các tệp có nội dung đọc được trong thư mục đang chọn mới được xử lý. Văn bản trắng cho 0 đoạn. Tệp chỉ có metadata hoặc đọc lỗi được bỏ qua. Nếu không bật watch, chạy scan lại sau khi sửa tài liệu.
- Chia theo dòng trống, rồi ưu tiên ranh giới câu và từ khi đoạn quá dài. Mỗi phần tối đa 1.200 ký tự và 256 token tính cả tiền tố và token đặc biệt. Các phần trong một đoạn dài có thể chồng nhau tối đa 100 ký tự để giữ ngữ cảnh.
- Bảng `vector_docs` gắn mã tệp với phiên bản mô hình và quy tắc chia đoạn. Bảng `vector_chunks` giữ thứ tự, vị trí ký tự, số token, mã SHA-256 của đoạn và vector 384 chiều. Mỗi vector gồm 1.536 byte float32 little-endian. Đoạn trích đọc từ nội dung hiện có trong SQLite.
- Khi scan hoặc watch cập nhật nội dung, SmartFile ẩn các đoạn cũ. Chạy lại build để tính phần mới. Các đoạn có cùng nội dung và cùng cấu hình trong một tệp được dùng lại. Nếu ranh giới cắt thay đổi thì có thể phải tính lại nhiều đoạn. Đổi tên làm phát sinh mã tệp mới có thể cần mã hóa lại.
- Xóa tệp hoặc mất quyền đọc sẽ loại vector khi chỉ mục ghi nhận thay đổi này. Việc ghi vector dùng giao dịch riêng cho từng tệp. Nếu đang tính mà chỉ mục đổi, hãy chạy lại build. Các tệp đã ghi thành công được giữ.
- Lệnh status chỉ đếm đoạn còn hiệu lực theo chỉ mục. Sau khi thử, dùng scan để chọn lại thư mục tài liệu ban đầu.

## Kiểm tra

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

Bộ kiểm thử tự động trên Linux đạt 84/84, gồm 10 ca mới dùng SQLite tạm và bộ mã hóa giả lập. Trên Windows, bài kiểm tra tạo liên kết tượng trưng có thể bị bỏ qua nếu thiếu quyền.

Kết quả chạy riêng E5 thật trên CPU Linux với cache ngoại tuyến.

| Tình huống | Vector tính mới | Số đoạn dùng lại |
|---|---:|---:|
| Lần đầu quét và tạo vector cho hai tệp mẫu Sprint 4 | 2 | 0 |
| Chạy lại khi hai tệp giữ nguyên | 0 | 2 |
| Tạo kho cho tệp Markdown dài dùng để kiểm tra | 14 | 0 |
| Chỉ sửa đoạn cuối tách bằng dòng trống | 1 | 13 |

Các số đo trên áp dụng cho bộ mẫu này. Chưa đo tốc độ trên GPU Windows hoặc đánh giá chất lượng tìm theo nghĩa.
