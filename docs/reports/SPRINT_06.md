# Sprint 6 · Tìm kiếm kết hợp và sắp xếp

Bản cập nhật dành cho SmartFile sau Sprint 5. Không thay đổi lược đồ SQLite hoặc cài thêm thư viện. Chỉ dùng dữ liệu trong phạm vi thư mục đang chọn. Nếu thư mục đã được lập chỉ mục và nội dung chưa đổi, có thể tìm ngay.

## Thử trên bộ mẫu Sprint 4

Trong PowerShell, đứng tại thư mục dự án và kích hoạt môi trường Python. Nếu cần chuyển lại thư mục mẫu, dừng watch trước khi dùng scan.

```powershell
python scripts/smartfile_cli.py search --help
python scripts/smartfile_cli.py tag list
python scripts/smartfile_cli.py search "phản hồi" --ext pdf --tag "FPT"
```

Nếu hai tài liệu đã được gắn nhãn FPT như ở Sprint 5, kết quả là một tệp BaoCao.pdf. PDF mẫu không chứa Agile nên khi thay từ khóa bằng Agile thì kết quả là 0. Để kiểm tra phạm vi và nhãn, chạy các lệnh sau. Chỉ gắn FPT nếu đúng là tài liệu bạn muốn đánh dấu.

```powershell
python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4
python scripts/smartfile_cli.py search "phản hồi"
python scripts/smartfile_cli.py tag find "FPT"
```

## Quy tắc kết hợp

| Tham số | Ý nghĩa |
|---|---|
| Từ khóa | Khớp chuỗi có dấu, không phân biệt hoa thường. Mặc định ưu tiên tên, đường dẫn rồi nội dung. Có thể bỏ từ khóa khi có bộ lọc. |
| --ext pdf --ext docx | Chấp nhận một trong hai loại. Nhận pdf, PDF hoặc .pdf. |
| --tag "FPT" --tag "Tuần 3" | Yêu cầu đủ cả hai nhãn. Trùng nhãn không làm tăng số điều kiện. |
| --min-size 1024 --max-size 2MiB | Tính cả hai mốc. Số trần tính theo byte. 1 KB là 1000 byte, 1 KiB là 1024 byte. |
| --from-date 2026-12-01 --to-date 2026-12-17 | Thời điểm sửa tệp từ đầu ngày đầu đến hết ngày cuối theo giờ máy. Có thể dùng riêng một mốc. |
| --sort name / size / modified / relevance | Chọn một tiêu chí. Mặc định relevance. Khi bằng nhau dùng đường dẫn để giữ thứ tự nhất quán. |
| --desc | Đảo chiều tiêu chí chính. Với modified, tệp mới nhất đứng đầu. |
| --limit 5 | Chỉ lấy tối đa 5 tệp sau khi lọc và sắp xếp. Số kết quả hiển thị là số tệp trả về. |
| --details | In thêm dung lượng theo byte và thời điểm chỉnh sửa đã lưu. |

Các nhóm điều kiện phải đồng thời thỏa mãn. Không chỉ định từ khóa thì phải có ít nhất một điều kiện loại tệp, nhãn, dung lượng hoặc ngày.

## Ví dụ

```powershell
python scripts/smartfile_cli.py search --ext pdf --ext docx --tag "FPT" --sort size --desc --details
python scripts/smartfile_cli.py search --tag "Thực tập" --tag "Tuần 3"
python scripts/smartfile_cli.py search --ext pdf --min-size 1KB --max-size 5MB
python scripts/smartfile_cli.py search "Agile" --from-date 2026-12-01 --sort modified --desc --limit 5
```

## Cách kiểm tra

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py" -v
```

Có 11 ca mới và 56 ca từ các Sprint trước. Ca liên kết trên Windows có thể bị bỏ qua khi tài khoản không có quyền tạo liên kết tượng trưng. Bộ lọc truy vấn trên chỉ mục đã ghi. Dùng watch hoặc quét lại sau khi chỉnh sửa tệp gốc.
