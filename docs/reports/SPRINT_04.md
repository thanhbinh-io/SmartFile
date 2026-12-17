# Sprint 4 · Tìm trong PDF và Word

Bản phát triển hướng tới v0.2.0, dùng sau Sprint 3. Windows, Python 3.12, watchdog 7.1.1 cho lệnh watch. Không thay đổi cấu trúc SQLite. Dừng watch trước khi cập nhật. Gói ZIP cập nhật scripts/smartfile_cli.py và bốn mô-đun reader, service, scanner, watcher trong src/smartfile. Kiểm tra thay đổi cục bộ trước khi giải nén.

## Chạy thử

Từ thư mục SmartFile trong PowerShell với môi trường .venv đã kích hoạt, chạy các lệnh sau.

```powershell
python -m pip install -r requirements-documents.txt
python -m unittest discover -s tests/unit -p "test_sprint*.py" -v
python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4
python scripts/smartfile_cli.py search "phản hồi"
```

Hai tài liệu mẫu chỉ chứa nội dung giả. Kết quả mong đợi là BaoCao.pdf (trang thứ hai) và BienBan.docx (một ô trong bảng). Các mã kết quả có thể khác nhau. Truy vấn “buổi trình diễn” chỉ khớp PDF. Truy vấn “kế hoạch cải tiến” chỉ khớp Word.

## Chuyển về thư mục cá nhân

Quét lại thư mục muốn tìm kiếm bằng scan hoặc watch. Sau khi nâng cấp, các bản ghi PDF và DOCX cũ cần một lượt quét để có nội dung. Khi watch đang chạy, thay đổi một bản sao tài liệu mẫu rồi tìm lại ở terminal thứ hai. Dừng bằng Ctrl+C.

## Cách đọc

- PDF dùng pypdf để đọc lớp chữ từng trang. Trang không có chữ trích xuất được sẽ tạo thông báo. Với tài liệu hỗn hợp, chương trình vẫn lưu phần chữ trích xuất được. Không có OCR, giải mã mật khẩu hay chỉ dẫn số trang trong kết quả.
- DOCX dùng python-docx để đọc đoạn văn và bảng trong thân tài liệu theo thứ tự xuất hiện. Bỏ qua nội dung file khóa Word bắt đầu bằng ~$ và định dạng .doc cũ. Không hỗ trợ ảnh, đầu trang, chân trang hay hộp văn bản. Giới hạn gói DOCX sau giải nén là 128 MiB.
- Nếu bộ đọc gặp tài liệu hỏng, thiếu thư viện hoặc không có lớp chữ, lệnh scan báo lưu ý. Vẫn có thể tìm theo tên và đường dẫn. Không trả lại đoạn trích của bản cũ.
- Chỉ quét tài liệu tin cậy. SQLite lưu toàn văn cục bộ ở %LOCALAPPDATA%\\SmartFile\\index.sqlite3. Tránh đưa dữ liệu cá nhân vào kho mã. Các PDF phức tạp có thể tốn nhiều RAM hoặc có thứ tự chữ khác với bố cục trên màn hình.

## Kiểm chứng

Đã chạy 44 kiểm thử trên Linux Python 3.12, gồm 34 ca của các Sprint trước và 10 ca mới. Đã thử riêng PDF chỉ chứa ảnh và xác nhận thông báo thiếu OCR. Cần chạy lại trên Windows. Trên máy chưa có quyền tạo liên kết tượng trưng, một ca của Sprint 1 có thể bị bỏ qua.

## Trước khi commit

Kiểm tra git status --short và git check-ignore -v tests/fixtures/sprint4/* để đảm bảo hai tệp mẫu được đưa vào commit cùng kiểm thử. Chỉ đưa tệp giả vào Git. Quản lý nhãn là phần tiếp theo.
