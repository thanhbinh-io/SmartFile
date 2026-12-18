# SmartFile

**SmartFile** là dự án quản lý tài liệu cá nhân chạy cục bộ trên máy tính, giúp bạn **lưu file theo cấu trúc tự chọn và tìm lại tài liệu kể cả khi chỉ nhớ một phần nội dung**.

> **Phạm vi hiện tại:** Dự án hiện có chương trình Python dùng `watchdog` để theo dõi thay đổi tệp và thư mục trong workspace. Các chức năng phân loại tài liệu, tìm kiếm ngữ nghĩa và hỏi đáp có dẫn nguồn (RAG) đang trong giai đoạn thiết kế và thực nghiệm.

## 1. Yêu cầu môi trường

- **Hệ điều hành:** Windows (sử dụng PowerShell trong VS Code hoặc Windows Terminal)
- **Python:** 3.12 kèm trình khởi chạy `py`
- **Phần cứng mục tiêu cho các thực nghiệm LLM sắp tới:** RAM ~20 GB, GPU NVIDIA RTX 2050 (4 GB VRAM)

## 2. Chạy trình theo dõi tệp trên Windows

Mở thư mục gốc `SmartFile` trong VS Code, chọn **Terminal → New Terminal** (PowerShell) và kiểm tra thư mục hiện tại có đủ 2 file cần thiết:

```powershell
Get-Item .\requirements.txt, .\scripts\file_watcher.py
```

### Lần đầu thiết lập

Nếu bạn đã tạo `.venv` và cài sẵn `watchdog`, có thể chuyển thẳng sang bước **Mỗi lần chạy**.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

### Mỗi lần chạy

```powershell
.\.venv\Scripts\python.exe .\scripts\file_watcher.py
```

- Lệnh gọi trực tiếp `python.exe` trong `.venv` nên chạy được ngay cả khi PowerShell chưa hiển thị `(.venv)`.
- Khi khởi động thành công, Terminal sẽ in `SmartFile Watchdog STARTED`.
- Giữ cửa sổ Terminal mở trong lúc theo dõi; nhấn `Ctrl+C` để dừng (`SmartFile Watchdog STOPPED`).

### Xem nhật ký hoạt động

Mở Terminal thứ hai tại thư mục gốc và đọc 10 dòng gần nhất:

```powershell
Get-Content .\experiments\logs\activity.log -Encoding UTF8 -Tail 10
```

*(Mẹo: thêm cờ `-Wait` vào cuối lệnh trên nếu muốn theo dõi log cập nhật theo thời gian thực.)*

**Lưu ý về nhật ký:**
- Chương trình ghi lại thời gian, loại thao tác (`CREATED`, `MODIFIED`, `DELETED`, `MOVED`), loại đối tượng (`FILE`/`FOLDER`) và đường dẫn tương đối.
- Một lần lưu file có thể phát sinh nhiều sự kiện liên tiếp.
- Chương trình tự bỏ qua các thư mục hệ thống/công cụ: `.venv`, `.git`, `__pycache__`, `.ipynb_checkpoints`, `logs`, `.vscode`.
- Nhật ký chỉ phản ánh khoảng thời gian chương trình đang chạy và **không** lưu bản sao nội dung để khôi phục file.

## 3. Thực nghiệm LLM trên máy cá nhân

Ba Notebook đã được khởi tạo sẵn trong `notebooks/` (kèm cấu hình mẫu trong `configs/`) để đo đạc và làm cơ sở thiết kế cho SmartFile:

| # | Notebook | Chủ đề nghiên cứu |
| :-: | :--- | :--- |
| 1 | [01_LLM_Local_Tokenization.ipynb](./notebooks/01_LLM_Local_Tokenization.ipynb) | Tokenization tiếng Việt / tiếng Anh và hiệu năng xử lý |
| 2 | [02_Temperature_TopP_Experiment.ipynb](./notebooks/02_Temperature_TopP_Experiment.ipynb) | Ảnh hưởng của `temperature` và `top_p` đến độ ổn định phân loại |
| 3 | [03_Context_Window_Hallucination.ipynb](./notebooks/03_Context_Window_Hallucination.ipynb) | Ảnh hưởng của ngữ cảnh, độ chính xác và khả năng thừa nhận thiếu dữ kiện |

- **Mô hình tham chiếu:** `Qwen/Qwen2.5-0.5B-Instruct`
- **Trạng thái:** `requirements.txt` hiện mới chỉ chứa thư viện cho `watchdog`. Các Notebook chưa có kết quả thực nghiệm được xác nhận.

## 4. Tài liệu liên quan

- [PROJECT_CONTEXT.md](./PROJECT_CONTEXT.md) — Bối cảnh, mục tiêu, phạm vi, nguyên tắc thiết kế và tiêu chí đánh giá.
- [PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md) — Bản đồ thư mục, trách nhiệm từng thành phần và quy ước đặt tên.
- [WORKLOG.md](./WORKLOG.md) — Nhật ký phát triển theo ngày, vấn đề gặp phải và cách xử lý.

---
> **Lưu ý riêng tư:** Trước khi chia sẻ mã nguồn hoặc tài liệu dự án, hãy kiểm tra kỹ tên file trong nhật ký, ảnh chụp màn hình và đầu ra (output) của Notebook để tránh lộ thông tin cá nhân hoặc nội bộ.

## SmartFile v0.2.0 · Hướng dẫn nhanh

Tìm một cụm từ trong tài liệu, lọc theo nhãn và mở đúng bản gốc trên Windows. SmartFile lưu chỉ mục trên máy, giữ nguyên cấu trúc thư mục của bạn. Các lệnh dưới đây chạy trong PowerShell tại thư mục gốc dự án với Python 3.12.

### Cài đặt hoặc nâng cấp

```powershell
if (-not (Test-Path .\.venv\Scripts\python.exe)) { py -3.12 -m venv .venv }
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install watchdog==7.1.1 -r requirements-documents.txt
```

Từ v0.1.0, dừng phiên watch cũ bằng Ctrl+C trước khi nâng cấp. Chạy lại scan để bổ sung nội dung PDF và DOCX vào chỉ mục hiện có. Không cần xóa cơ sở dữ liệu.

### Tìm một cụm từ trong hai tài liệu mẫu

```powershell
& $python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4 --preview
& $python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4
& $python scripts/smartfile_cli.py search "phản hồi"
```

Truy vấn trả về BaoCao.pdf và BienBan.docx. Lệnh đầu chỉ xem trước. Lệnh thứ hai chọn thư mục mẫu làm phạm vi tìm kiếm. Khi dùng tài liệu cá nhân, thay đường dẫn mẫu bằng thư mục của bạn.

### Gắn nhãn và lọc

Nhập mã số bên cạnh BaoCao.pdf khi được hỏi. Mã số có thể khác giữa các máy.

```powershell
$pdfId = Read-Host "Mã số của BaoCao.pdf"
& $python scripts/smartfile_cli.py tag add $pdfId "Thực tập" "Tuần 3"
& $python scripts/smartfile_cli.py search "phản hồi" --ext pdf --tag "Thực tập" --details
& $python scripts/smartfile_cli.py search --ext pdf --ext docx --sort size --desc --limit 5
& $python scripts/smartfile_cli.py open $pdfId --folder
```

Lặp `--ext` để chọn một trong các loại tệp. Lặp `--tag` để yêu cầu đủ các nhãn. Dùng `search --help` để xem bộ lọc ngày sửa và dung lượng.

### Theo dõi và bảo toàn nhãn

```powershell
& $python scripts/smartfile_cli.py watch .\tests\fixtures\sprint4
```

Giữ terminal đang chạy và tìm kiếm từ terminal khác. Dùng Ctrl+C để dừng trước khi đổi thư mục. Sau khi đổi tên hoặc chuyển tệp, dùng `tag missing` để tìm liên kết cũ. Kiểm tra mã mới trước khi dùng `tag rebind`.

### Dữ liệu và giới hạn

- Chỉ quét thư mục tin cậy. Tại `%LOCALAPPDATA%\SmartFile`, index.sqlite3 lưu đường dẫn và toàn văn đọc được, tags.sqlite3 lưu nhãn thủ công. Đổi phạm vi không xóa chỉ mục cũ. Sao lưu tệp nhãn khi SmartFile đã dừng.
- Nhãn gắn với thư mục gốc và đường dẫn tương đối. Tệp khác thay thế ở đúng đường dẫn có thể nhận nhãn cũ.
- Tìm trong TXT, Markdown UTF-8, PDF có lớp chữ và đoạn văn, bảng trong DOCX. Chưa có OCR, hỗ trợ nội dung .doc cũ hoặc tìm kiếm ngữ nghĩa. CLI chạy cục bộ, không cần GPU.

### Kiểm thử

```powershell
& $python -m unittest discover -s tests/unit -p "test_sprint*.py" -v
```

Xem [lịch sử thay đổi](CHANGELOG.md) và [kiểm thử v0.2.0](docs/reports/RELEASE_v0.2.0.md).
