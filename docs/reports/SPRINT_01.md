# Sprint 1 · Tìm và mở tài liệu trên Windows

Bản triển khai thử US-01, US-02 và US-04. Dùng Python 3.12 và thư viện chuẩn. Lệnh chạy từ thư mục dự án với môi trường .venv của SmartFile. Giải nén vào thư mục chứa src, scripts, docs và tests. Gói chỉ chứa các tệp mới, không kèm cơ sở dữ liệu hoặc dữ liệu cá nhân.

## 1. Xem trước và quét

```powershell
python scripts/smartfile_cli.py scan .\docs\requirements --preview
python scripts/smartfile_cli.py scan .\docs\requirements
python scripts/smartfile_cli.py search "SRS.md"
```

Xem trước chỉ đọc thông tin tệp và in danh sách. Quét thật ghi chỉ mục vào `%LOCALAPPDATA%\SmartFile\index.sqlite3`. Mỗi lần quét thành công sẽ chọn thư mục vừa quét làm phạm vi tìm kiếm. Tệp trong thư mục cũ vẫn có metadata trong SQLite. Chọn thư mục tài liệu cụ thể để tránh quét cả ổ đĩa. Thư mục mẫu có 4 tệp Markdown và có thể có thêm .gitkeep.

## 2. Mở kết quả

Lấy số trong ngoặc vuông của dòng chứa SRS.md. Thay 3 dưới đây bằng số vừa thấy.

```powershell
python scripts/smartfile_cli.py open 3 --folder
python scripts/smartfile_cli.py open 3
```

Mở thư mục trước để xác nhận đúng tài liệu. Lệnh mở tệp sử dụng ứng dụng mặc định của Windows cho TXT, Markdown, PDF, DOCX, XLSX, PPTX và CSV. Nếu chưa gán ứng dụng cho Markdown, hãy mở từ thư mục bằng VS Code. Các loại khác chỉ mở thư mục chứa tệp.

## 3. Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint1.py" -v
```

Các kiểm thử tạo thư mục và chỉ mục tạm. Kiểm thử liên kết có thể hiện skipped khi tài khoản Windows không tạo được liên kết tượng trưng. Tests dùng unittest và cũng tương thích với pytest. Hai thao tác mở thật trong mục 2 cần kiểm tra trực tiếp trên Windows.

## 4. Phạm vi và giới hạn

- Tìm chuỗi con trong tên hoặc đường dẫn tương đối, không phân biệt hoa thường, giữ dấu tiếng Việt. Ưu tiên khớp tên.
- Quét thủ công khi có thay đổi. Khi lỗi một nhánh, giữ bản ghi cũ của nhánh đó và báo quét chưa đầy đủ. Khi mất gốc, không thay chỉ mục bằng tập rỗng.
- Bỏ qua liên kết, junction và các reparse point khác, nên một số tệp lưu theo yêu cầu trên đám mây có thể không xuất hiện.
- Mã kết quả gắn với đường dẫn trong chỉ mục. Nếu thay thế tệp khác tại đúng đường dẫn đó, lần mở tiếp theo sẽ mở bản hiện có. Chỉ mở tài liệu tin cậy.
- Sprint 2 sẽ bổ sung tìm trong nội dung. Sprint 3 sẽ theo dõi thay đổi. Hiện tại không tải mô hình AI hay khởi chạy file_watcher.py.
