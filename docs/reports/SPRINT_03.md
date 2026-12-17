# Sprint 3 · Tự động cập nhật chỉ mục

Phạm vi US-05, US-06, US-09. Áp dụng sau Sprint 2. Dùng Python 3.12 và watchdog 7.1.1. Script cũ `scripts/file_watcher.py` tiếp tục ghi nhật ký hoạt động dự án độc lập. Để cập nhật SQLite, chạy lệnh `watch` của SmartFile.

## Kiểm tra trước khi chạy

Từ thư mục dự án, xác nhận đang ở nhánh feature/file-watcher. Gói cập nhật hai tệp đã có là scripts/smartfile_cli.py và src/smartfile/repository.py. Kiểm tra thay đổi riêng bằng git status trước khi giải nén. Các tệp mới gồm src/smartfile/watcher.py, tests/unit/test_sprint3.py và tài liệu này.

```powershell
python -m pip show watchdog
python -m unittest discover -s tests/unit -p "test_sprint*.py" -v
```

Nếu tạo môi trường Python mới và chưa có thư viện, chạy `python -m pip install watchdog==7.1.1`. Khi chia sẻ dự án, kiểm tra xem requirements.txt đã ghi phụ thuộc này chưa.

## Thử với hai cửa sổ PowerShell

Dùng hai terminal của VS Code cùng ở thư mục SmartFile. Thư mục tạm và chỉ mục của ví dụ này tách riêng để không thay đổi thư mục tìm kiếm đang chọn. Dùng cùng đường dẫn Demo ở cả hai cửa sổ. Chọn tên mới nếu thư mục thử đã có dữ liệu riêng. Chỉ tạo tệp giả trong thư mục này.

**Terminal 1** — Tạo thư mục và chạy đến khi thấy thông báo đang theo dõi.

```powershell
$demo = Join-Path $env:TEMP 'SmartFile-Sprint3-Demo'
$env:LOCALAPPDATA = Join-Path $demo 'local'
$files = Join-Path $demo 'docs'
New-Item -ItemType Directory -Path $files -Force | Out-Null
.\.venv\Scripts\python.exe scripts/smartfile_cli.py watch $files
```

**Terminal 2** — Tạo tệp văn bản rồi đợi thông báo đồng bộ ở Terminal 1 trước khi tìm kiếm.

```powershell
$demo = Join-Path $env:TEMP 'SmartFile-Sprint3-Demo'
$env:LOCALAPPDATA = Join-Path $demo 'local'
$files = Join-Path $demo 'docs'
$note = Join-Path $files 'NhatKy.txt'
Set-Content -LiteralPath $note -Value 'Họp đầu tuần' -Encoding UTF8
Start-Sleep -Seconds 2
.\.venv\Scripts\python.exe scripts/smartfile_cli.py search 'Họp đầu tuần'
```

1. Đổi nội dung NhatKy.txt thành “Họp cuối tuần” và lưu UTF-8. Tìm lại cả hai cụm. Chỉ cụm mới còn kết quả.
2. Đổi tên thành TongKet.txt, tạo thư mục OnTap và chuyển tệp mẫu vào đó. Kiểm tra đường dẫn hiển thị sau từng bước.
3. Xóa riêng tệp giả vừa tạo. Tìm “Họp cuối tuần” trả về 0 kết quả.
4. Dừng bằng Ctrl+C ở Terminal 1. Đóng cả hai terminal thử trước khi dùng lại chỉ mục thật. Biến LOCALAPPDATA chỉ thay đổi trong từng phiên terminal trên.

## Dùng với chỉ mục thật

Trong terminal mới ở thư mục SmartFile, chạy `python scripts/smartfile_cli.py watch .\docs\requirements`. Từ terminal thứ hai cùng dự án, chạy `python scripts/smartfile_cli.py search "Agile"`. Dừng bằng Ctrl+C. Lần chạy tiếp theo tự quét lại để thu nhận thay đổi khi tắt.

## Cách hoạt động

- Observer lắng nghe trước lần quét đầu tiên. Bộ nhận chỉ gom đường dẫn, luồng điều phối ghi SQLite. Các sự kiện liên tiếp được gom trong khoảng 350 ms. Trên Windows, bỏ qua thay đổi thời gian truy cập do chính thao tác đọc tệp.
- Khi có sự kiện tệp, đọc trạng thái hiện tại của đường dẫn đã thay đổi, gồm cả đích đổi tên. Ghi các thay đổi cùng đợt trong một giao dịch. Xóa khỏi chỉ mục không xóa bản gốc.
- Khi tạo, đổi tên, xóa thư mục, mất sự kiện do tràn bộ đệm hoặc đợt thay đổi vượt 512 đường dẫn, quét lại toàn bộ. Sau lỗi đọc, thử quét lại sau 30 giây.
- Nếu gốc đang theo dõi mất kết nối, giữ chỉ mục cũ và thử lại sau 2 giây. Khi kết nối lại, tạo Observer mới và quét lại. Trong lúc ngắt kết nối, kết quả có thể đã cũ.
- Chỉ chạy một lệnh watch với một chỉ mục. Dừng watch trước khi đổi phạm vi bằng scan. Theo dõi có hiệu lực trong lúc terminal chạy. Không cài dịch vụ nền.
- Chọn thư mục tài liệu riêng. Cùng quy tắc với scan, tệp .txt và .md được lưu toàn văn trong SQLite cục bộ. Không quét toàn bộ kho mã hay ổ đĩa. Không đưa cơ sở dữ liệu lên Git.

## Xác minh

Đã chạy kiểm thử trên Linux Python 3.12 với watchdog 7.1.1. Có kiểm thử Observer thật và kiểm tra mất kết nối bằng cách tạm di chuyển thư mục trong quá trình chạy. Chưa thử trên Windows hoặc rút ổ đĩa vật lý. Windows có thể bỏ qua kiểm thử liên kết nếu thiếu quyền tạo symlink.
