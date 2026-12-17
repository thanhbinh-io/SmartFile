# Sprint 2 · Tìm kiếm nội dung cục bộ

Bản cập nhật cho Sprint 1 · Python 3.12 · Không cần cài thêm gói.

## Cách chạy trong PowerShell

Từ thư mục gốc SmartFile, chạy lần lượt các lệnh sau.

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py" -v
python scripts/smartfile_cli.py scan .\docs\requirements
python scripts/smartfile_cli.py search "Agile"
python scripts/smartfile_cli.py search "phản hồi"
```

Phải quét lại để bổ sung nội dung vào các dòng metadata đã có. Chế độ --preview chỉ liệt kê thông tin tệp. Khi dùng bộ tài liệu mẫu gốc, Agile xuất hiện trong bốn tệp Markdown. Mã số bên cạnh kết quả có thể khác nhau giữa các máy.

## Luồng xử lý

1. scanner.py lấy danh sách tệp, giữ nguyên quy tắc kiểm tra đường dẫn của Sprint 1.
2. service.py chuyển từng tệp cho reader.py. Tệp .md và .txt được đọc dưới dạng UTF-8, có thể kèm BOM. Chữ tiếng Việt được chuẩn hóa NFC. Các loại tệp khác chỉ lưu metadata.
3. repository.py cập nhật tên, đường dẫn, trạng thái và nội dung trong cùng giao dịch. Dữ liệu của lần quét trước được nhận diện theo thư mục gốc và đường dẫn tương đối.
4. search.py nhận kết quả theo thứ tự khớp tên, đường dẫn rồi nội dung. Mỗi đường dẫn chỉ xuất hiện một lần. Nếu nội dung khớp, kết quả có đoạn trích quanh lần xuất hiện đầu tiên, giữ nguyên kiểu chữ và dấu.
5. Nếu một tệp không đọc được, hệ thống giữ thông tin đường dẫn, loại bỏ nội dung cũ khỏi kết quả, báo lỗi và tiếp tục quét các tệp khác. Quét lại sau khi khắc phục.

## Kiểm chứng theo User Stories

| Story | Kiểm tra |
|---|---|
| US-03 | Tìm cụm từ tiếng Việt, tên trùng nội dung, xếp hạng, đoạn trích và ký tự đặc biệt |
| US-07 | Quét lại sau khi thêm, sửa, xóa. Kiểm tra ID ổn định và giới hạn tìm theo gốc đang chọn |
| US-08 | Giả lập lỗi quyền đọc và UTF-8 sai, tìm theo tên, kiểm tra khả năng phục hồi |

Đã chạy 15 kiểm thử cũ và 9 kiểm thử mới trên Linux với Python 3.12. Kiểm thử tự động mô phỏng mở tệp. Windows có thể bỏ qua kiểm thử liên kết nếu tài khoản thiếu quyền tạo liên kết.

## Phạm vi và riêng tư

- Chỉ mục tại `%LOCALAPPDATA%\SmartFile\index.sqlite3` lưu toàn văn và khóa tìm kiếm dạng đọc được. Chỉ quét thư mục bạn muốn lập chỉ mục. Đổi thư mục tìm kiếm vẫn giữ các chỉ mục cũ trên ổ đĩa.
- Không tải AI và không gửi nội dung ra mạng. Chưa đọc nội dung PDF hay Word. Tìm theo chuỗi con có dấu, chưa có tìm ngữ nghĩa.
- Mỗi tệp văn bản được đọc trọn vào RAM, lần quét mới đọc lại các tài liệu. Ưu tiên thử trên tập nhỏ trước. Sau khi thay đổi tệp, cần chạy lại scan.
