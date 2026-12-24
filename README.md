# SmartFile

**SmartFile** là dự án quản lý tài liệu cá nhân chạy cục bộ trên máy tính, giúp bạn **lưu file theo cấu trúc tự chọn và tìm lại tài liệu kể cả khi chỉ nhớ một phần nội dung**.

> **Phạm vi hiện tại:** Dự án hiện có chương trình Python dùng `watchdog` để theo dõi thay đổi tệp và thư mục trong workspace. SmartFile hỗ trợ phân loại tài liệu, tìm kiếm ngữ nghĩa và hỏi đáp có dẫn nguồn (RAG) trên máy cục bộ.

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
Các notebook đã có kết quả thực nghiệm. Xem hướng dẫn cài đặt bên dưới.

## 4. Tài liệu liên quan

- [PROJECT_CONTEXT.md](./PROJECT_CONTEXT.md) — Bối cảnh, mục tiêu, phạm vi, nguyên tắc thiết kế và tiêu chí đánh giá.
- [PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md) — Bản đồ thư mục, trách nhiệm từng thành phần và quy ước đặt tên.
- [WORKLOG.md](./WORKLOG.md) — Nhật ký phát triển theo ngày, vấn đề gặp phải và cách xử lý.

---
> **Lưu ý riêng tư:** Trước khi chia sẻ mã nguồn hoặc tài liệu dự án, hãy kiểm tra kỹ tên file trong nhật ký, ảnh chụp màn hình và đầu ra (output) của Notebook để tránh lộ thông tin cá nhân hoặc nội bộ.

## SmartFile v1.0.0 · Hướng dẫn nhanh

SmartFile giúp bạn tìm và đọc tài liệu trên Windows. Giao diện desktop và dòng lệnh dùng chung thư mục đang chọn, chỉ mục SQLite, nhãn và vector E5. Các thao tác tìm kiếm và hỏi đáp chạy tại máy.

### Bản Windows

Bản Core hỗ trợ quản lý tệp, tìm từ khóa, đọc PDF/DOCX và các chức năng theo quy tắc. Bản AI cần thư viện AI khi đóng gói. Trọng số Qwen và E5 lưu riêng. Trên bản AI đã đóng gói, vào Cài đặt → Giới thiệu và mô hình → Chọn thư mục mô hình, chọn thư mục models có sẵn rồi mở lại. Bản chạy từ mã dùng models trong dự án. [Cài đặt và cấu hình AI](docs/reports/RELEASE_v1.0.0.md).

### Lưu ý khi nâng cấp từ v0.9.1

Dừng watcher cũ trước khi cập nhật. Nếu đã quét bằng v0.9.1, giữ nguyên chỉ mục. Khi watcher đang khởi động mà có một lượt chọn thư viện khác, watcher cũ dừng. Khởi động lại watch cho thư viện muốn theo dõi.

Khi chỉ đổi hoa/thường bên ngoài ứng dụng mà đích còn nhãn cũ, SmartFile giữ nhãn của tệp đã nhận diện. Các nhãn cũ ở đích được tách riêng. Chạy `python scripts/smartfile_cli.py tag missing` để xem. Mã bắt đầu bằng `/@missing/` là khóa khôi phục trong SQLite. Đối chiếu đúng tệp bằng search trước khi dùng `tag rebind`. Không cần tạo thư mục mang tên mã đó.

Hệ thống có thể trích trực tiếp một câu chứa số lượng nếu câu khớp cấu trúc câu hỏi. Luôn đối chiếu câu trả lời với nguồn. Các quy tắc ngôn ngữ chưa bao quát hết cách diễn đạt, đơn vị và mâu thuẫn trong tài liệu.

### Sau khi cập nhật từ v0.9.0

Dừng watcher cũ. Quét lại từng thư viện trước khi đổi tên bên ngoài SmartFile để ghi nhận diện tệp. Sau đó cập nhật vector. Việc tách dòng trong PDF có thể làm thay đổi các đoạn đã lưu. Nhãn cũ đã mất liên kết trước khi nâng cấp cần đối chiếu thủ công.

Tệp lớn hơn 64 MiB và PDF mã hóa chỉ được lập chỉ mục theo thông tin tệp. Chưa hỗ trợ OCR hoặc nhập mật khẩu. Tài liệu đã chuyển sang thư mục khác trong cùng thư viện vẫn được tính khi quét trùng.

### Mở ứng dụng

Nếu đã dùng v0.9.0, giữ môi trường ảo, dữ liệu và mô hình hiện tại. Mở PowerShell tại thư mục gốc dự án.

```powershell
& .\.venv\Scripts\python.exe scripts/smartfile_gui.py
```

Nếu chưa có môi trường Python, xem phần cài đặt bên dưới. Nếu máy thiếu Tkinter, mở trình cài Python 3.12, chọn Modify và bật Tcl/Tk and IDLE.

1. **Chọn thư mục** để quét tài liệu khi chưa có chỉ mục. Dừng phiên watch cũ trước khi đổi thư mục. Phạm vi mới áp dụng cả cho CLI.
2. Nhấn **Ctrl+F**, nhập tên hoặc cụm từ. Dùng **Bộ lọc** để giới hạn theo nhãn, dung lượng và ngày sửa. **Esc** trên trang danh sách xóa truy vấn, xóa bộ lọc và đặt lại chế độ tìm cùng thứ tự sắp xếp.
3. Chọn một tệp để đọc đoạn trích. **Chi tiết và nhãn** cho phép gắn hoặc gỡ nhãn. Nhấp đúp để mở tệp được hỗ trợ.
4. Sau khi sửa tài liệu ngoài phiên watch, chọn **Quét lại** rồi **Cập nhật vector** trước khi tìm theo nghĩa. **F5** đọc lại chỉ mục hiện tại.
5. Chọn **Ngữ nghĩa** hoặc **Kết hợp**, nhập truy vấn và nhấn Enter. Chọn thứ tự **Liên quan** để xếp theo điểm.

### Không gian làm việc

- **Tổng quan** hiển thị số tệp, dung lượng, số tệp đọc được, số mục yêu thích, biểu đồ định dạng và sáu tệp sửa gần nhất. Nhấn một tên để chọn tệp trong thư viện.
- Nhấn **Ctrl+K** để tìm nhanh theo tên hoặc đường dẫn. Dùng **Ctrl+F** để tìm nội dung, ngữ nghĩa hoặc kết hợp. Nhấn Enter hoặc nút Tìm kiếm để lưu truy vấn khi đang bật lịch sử.
- Trong **Tất cả tệp**, chọn tệp rồi bấm ☆ để đánh dấu. Nhấn ★ để bỏ. **Mở gần đây** ghi các lần yêu cầu mở tài liệu thành công từ giao diện.
- Mở **Cài đặt** bằng **Ctrl+,**. Chọn giao diện sáng hoặc tối và thiết bị AI mặc định. Có thể tắt ghi lịch sử và xóa lịch sử mở cùng truy vấn của thư viện hiện tại.
- Thanh dưới hiển thị mức sử dụng RAM nếu có `psutil`. Với GPU NVIDIA, ứng dụng dùng `nvidia-smi` để đọc mức tải và VRAM. Dấu gạch ngang biểu thị thiếu số liệu. Có thể tắt theo dõi trong Cài đặt.

### Trợ lý AI

Nhấn **Trợ lý AI** ở cửa sổ chính. Chọn thiết bị `auto` để tự phát hiện CUDA hoặc `cpu` nếu thiếu VRAM.

| Chế độ | Phạm vi và kết quả |
|---|---|
| Hỏi tài liệu | Tìm trên toàn thư mục đang chọn, kể cả tệp ngoài bộ lọc. Kiểm tra đoạn dẫn và bấm nút nguồn để mở tệp. |
| Tóm tắt | Trích các đoạn từ tệp đang chọn. Tùy chọn viết thêm bản nháp bằng Qwen. |
| Phân loại và nhãn | Đọc gợi ý cho tệp đã chọn. Đánh dấu từng nhãn rồi xác nhận để lưu. |
| Gợi ý lưu trữ | Xem tên đề xuất và tối đa ba thư mục kèm lý do. |
| Chat Qwen | Nhận nội dung tự nhập và tối đa ba lượt trước trong phiên. Dùng Xóa chat để bỏ lịch sử. |

Khi muốn đổi tệp, quay về thư viện và chọn lại. Kiểm tra thông tin quan trọng trong bản gốc vì Qwen có thể thêm chi tiết hoặc đổi ngôn ngữ.

### Tìm tài liệu trùng

Sau khi quét thư viện, nhấn **Tệp trùng**. Xem theo nhóm trùng hoàn toàn hoặc đối chiếu từng cặp gần giống. Có thể xuất CSV và chuyển những bản trùng đã chọn vào thư mục riêng sau khi xác nhận. Mỗi nhóm phải giữ lại ít nhất một tệp tại chỗ. Xem [giới hạn so sánh và cách hoàn tác](docs/reports/RELEASE_v0.8.0.md).

### Sắp xếp tài liệu

Thử lần đầu với bản sao tài liệu trong thư viện riêng. Thao tác xác nhận sẽ thay đổi tệp trên đĩa.

1. Mở **Cấu trúc lưu trữ**. Nhập `Thực tập/Báo cáo tuần` và mô tả “Báo cáo tiến độ thực tập”. Nhấn **Cập nhật bản nháp** rồi **Lưu cấu trúc**. Nếu thư mục chưa tồn tại, chọn **Xem trước và tạo** rồi **Xác nhận tạo**.
2. Chọn tệp ở thư viện, mở **Trợ lý AI → Gợi ý lưu trữ → Đề xuất**. Qwen hỗ trợ nhận diện từ khóa, E5 so sánh nội dung với thư mục. Có thể bật **Chỉ dùng quy tắc** để bỏ qua cả hai mô hình.
3. Nhấn **Chọn nơi lưu**. Với tệp tại gốc, có thể chọn dấu `.` để giữ nguyên thư mục hoặc dùng **Đổi tên tại gốc**. Chọn thư mục đã tạo, chỉnh tên nếu cần và giữ nguyên đuôi tệp. Bấm **Xem lại** và đối chiếu hai đường dẫn. Nếu đồng ý, xác nhận để chuyển tệp gốc. Tệp và nhãn tại đích có thể khiến thao tác bị chặn.
4. Để quay lại, mở **Trợ lý AI → Lịch sử di chuyển → Hoàn tác mục đã chọn**. Kiểm tra đường dẫn rồi xác nhận. Nếu nội dung đã thay đổi hoặc đường dẫn cũ bị chiếm, kiểm tra thủ công trước khi tiếp tục.

### Dòng lệnh

| Nhu cầu | Lệnh trong CLI |
|---|---|
| Tên, đường dẫn hoặc cụm từ chính xác | `search "phản hồi"` |
| Ý chính, có thể diễn đạt bằng từ khác | `semantic "nhóm thu thập ý kiến bằng cách nào?"` |
| Ý chính và một vài từ đặc trưng | `semantic "ý kiến sau buổi trình diễn" --hybrid` |
| Đọc nhanh một tệp | `summarize ID` |
| Xem gợi ý nhãn | `classify ID` |
| Hỏi Qwen bằng nội dung tự nhập | `llm chat` |
| Xem đoạn nguồn trước khi hỏi | `rag context "Ai phụ trách tổng hợp phản hồi?"` |
| Hỏi tài liệu trong chỉ mục | `rag ask "Ai phụ trách tổng hợp phản hồi?" --stats` |
| Đánh giá trên hai tệp mẫu | `rag evaluate` |

### Môi trường trên Windows

Chạy PowerShell tại thư mục gốc dự án. Nếu môi trường của bạn đã chạy được v0.9.0, đặt biến `$python` và bỏ qua các lệnh cài đặt.

```powershell
if (-not (Test-Path .\.venv\Scripts\python.exe)) { py -3.12 -m venv .venv }
$python = ".\.venv\Scripts\python.exe"
```

Với môi trường mới, cài bộ đọc và theo dõi tệp. Dòng cuối cài PyTorch cho CPU. Nếu đã có PyTorch hỗ trợ CUDA, giữ bản đó và chỉ cài các thư viện còn thiếu.

```powershell
& $python -m pip install watchdog==7.1.1 -r requirements-documents.txt
& $python -m pip install transformers==5.27.1 huggingface-hub safetensors
& $python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
```

Để tìm theo nghĩa hoặc hỏi đáp có nguồn, nếu máy chưa có E5, tải một lần vào `models/`. Tệp mô hình và tokenizer chiếm khoảng 493 MB. Các lệnh vector và semantic dùng bộ nhớ đệm cục bộ.

```powershell
& $python scripts/embedding_demo.py --download
```

Nếu cài mới trên cấu hình thử nghiệm RTX 2050 với CUDA 12.6, có thể thay dòng cài PyTorch CPU bằng lệnh sau.

```powershell
& $python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cu126
```

Cài thêm `psutil` bằng `& $python -m pip install psutil` để xem RAM. Các tệp YAML trong `configs/` phục vụ thực nghiệm. Dùng Cài đặt trong giao diện và tham số CLI để chọn thiết bị.

### Hỏi Qwen

```powershell
& $python scripts/smartfile_cli.py llm status
```

Nếu thiếu Qwen, chạy `& $python scripts/smartfile_cli.py llm download` một lần. Cần khoảng 1 GB cho mô hình và tokenizer. E5 dùng cho tìm kiếm theo nghĩa, còn Qwen dùng cho sinh văn bản. Sau khi tải xong, các lệnh có thể chạy ngoại tuyến.

```powershell
& $python scripts/smartfile_cli.py llm ask "Dự án tên là SmartFile. Tên dự án là gì?" --stats
& $python scripts/smartfile_cli.py llm chat --stats
```

Trong chat, dùng `/clear` để bỏ lịch sử khỏi lượt tiếp theo và `/exit` để thoát. Một phiên giữ tối đa ba cặp hỏi đáp trước trong RAM. Nội dung trên màn hình và lịch sử lệnh của PowerShell có thể vẫn còn. Khi thiếu VRAM, thêm `--device cpu` vào lệnh hỏi, tóm tắt hoặc phân loại.

### Tóm tắt và duyệt nhãn

Nếu chưa có chỉ mục, chạy scan theo hướng dẫn bên dưới. Chọn mã từ kết quả search, chẳng hạn mã của BaoCao.pdf trong bộ mẫu. Chạy lại search nếu đổi thư mục.

```powershell
& $python scripts/smartfile_cli.py search "phản hồi"
$fileId = Read-Host "Mã tài liệu cần phân tích"
& $python scripts/smartfile_cli.py summarize $fileId --stats
& $python scripts/smartfile_cli.py summarize $fileId --rewrite --stats
& $python scripts/smartfile_cli.py classify $fileId --stats
```

Mặc định, summarize trả tối đa hai đoạn trích. Với tệp rất ngắn, chương trình có thể hiển thị trực tiếp cả phần văn bản mà không cần nạp Qwen. Tùy chọn `--rewrite` thêm bản nháp diễn đạt lại. Đối chiếu mọi chi tiết với nguồn trước khi dùng.

Lệnh classify chỉ xem trước. Dùng `--rules-only` để bỏ qua Qwen. Nếu muốn gắn nhãn, chạy hai lệnh sau.

```powershell
& $python scripts/smartfile_cli.py classify $fileId --apply
& $python scripts/smartfile_cli.py tag show $fileId
```

Nhập số của các nhãn muốn gắn, chẳng hạn `1,3`, hoặc `*` để chọn tất cả. Kiểm tra tên rồi nhập `y` để lưu. Nhấn Enter để hủy. Tệp gốc giữ nguyên. Nếu tài liệu hoặc danh sách nhãn đã đổi, chạy lại sau khi cập nhật chỉ mục.

### Tạo chỉ mục và tìm trên bộ mẫu

Dừng phiên watch cũ bằng Ctrl+C trước khi đổi thư mục. Lệnh scan chọn thư mục mẫu làm phạm vi tìm kiếm. Nếu đã có chỉ mục và muốn giữ phạm vi hiện tại, bỏ qua dòng scan. Chỉ cần vector build cho tìm kiếm theo nghĩa khi chưa có vector hoặc vừa thay đổi nội dung.

```powershell
& $python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4
& $python scripts/smartfile_cli.py vector build
& $python scripts/smartfile_cli.py vector status
& $python scripts/smartfile_cli.py search "phản hồi"
$q = "Nhóm đã tiếp nhận ý kiến sau buổi trình diễn như thế nào?"
& $python scripts/smartfile_cli.py semantic $q
& $python scripts/smartfile_cli.py semantic $q --hybrid --top-k 1
```

Với hai tệp mẫu, tìm theo nghĩa xếp BienBan.docx đầu tiên. Thêm `--hybrid` đưa BaoCao.pdf lên đầu nhờ các từ trùng với đoạn nói về buổi trình diễn. Đọc trích đoạn để kiểm tra. Điểm xếp hạng không biểu thị xác suất đúng.

### Hỏi tài liệu và kiểm tra nguồn

Ví dụ sau dùng bộ mẫu Sprint 4 vừa lập chỉ mục. E5 tìm các đoạn liên quan. SmartFile dùng tokenizer Qwen để giới hạn đầu vào và kiểm tra nguồn trước khi hiển thị kết quả.

```powershell
$q = "Ai chịu trách nhiệm tổng hợp phản hồi?"
& $python scripts/smartfile_cli.py rag context $q --ext docx
& $python scripts/smartfile_cli.py rag ask $q --stats
& $python scripts/smartfile_cli.py rag ask "Doanh thu của dự án là bao nhiêu?"
```

Trong biên bản mẫu, hàng “Tổng hợp phản hồi” ghi “Nhóm kiểm thử”. Khi xác định được hàng khớp, SmartFile trả lời trực tiếp từ bảng. Với câu hỏi khác có nguồn, Qwen tạo bản nháp. Khi không xác minh được câu trả lời, CLI có thể hiện đoạn liên quan để đối chiếu. Mã [S1] chỉ áp dụng trong lần hỏi hiện tại. Kiểm tra đường dẫn và số đoạn trước khi sử dụng kết quả.

### Đánh giá nhanh

```powershell
& $python scripts/smartfile_cli.py rag evaluate
```

Lệnh dùng chỉ mục tạm với bản sao hai tệp mẫu, giữ nguyên thư mục đang chọn. Để lưu kết quả, thêm `--csv ".\experiments\results\rag_eval_01.csv"` và chọn tên mới cho mỗi lần chạy. Xem cách đọc điểm trong [báo cáo Sprint 15](docs/reports/SPRINT_15.md).

### Lọc và mở tài liệu

Nhập mã hiện bên cạnh BaoCao.pdf. Lệnh tag add lưu nhãn vào dữ liệu cục bộ.

```powershell
$pdfId = Read-Host "Mã số của BaoCao.pdf"
& $python scripts/smartfile_cli.py tag add $pdfId "FPT" "Tuần 3"
& $python scripts/smartfile_cli.py semantic "ý kiến sau buổi trình diễn" --hybrid --ext pdf --tag FPT
& $python scripts/smartfile_cli.py vector show $pdfId
& $python scripts/smartfile_cli.py open $pdfId --folder
```

Lặp `--ext` để chọn nhiều định dạng, lặp `--tag` để yêu cầu đủ nhãn. Dùng `search --help` cho lọc dung lượng và ngày sửa. Dùng `semantic --help` cho ngưỡng điểm, giới hạn số tệp và lựa chọn CPU hoặc CUDA.

### Khi tệp thay đổi

- Chạy lại scan trên thư mục cần tìm hoặc theo dõi bằng `& $python scripts/smartfile_cli.py watch .\tests\fixtures\sprint4`. Thay đường dẫn mẫu bằng thư mục của bạn. Dùng cửa sổ PowerShell khác nếu watch đang chạy.
- Khi chỉ mục ghi nhận nội dung đổi, đoạn cũ được ẩn. Chạy lại `vector build` để cập nhật. Chương trình dùng lại vector của các đoạn còn khớp trong cùng tệp. Dùng `vector build --rebuild` để tính lại toàn bộ phạm vi hiện tại.
- SmartFile cập nhật nhãn khi chuyển tệp bằng trợ lý. Nếu di chuyển bên ngoài ứng dụng, quét lại rồi kiểm tra `tag missing` và `tag rebind`. Kiểm tra nhãn khi thay một tệp khác vào cùng đường dẫn.

### Lưu trữ và giới hạn

- `%LOCALAPPDATA%\SmartFile\index.sqlite3` lưu đường dẫn, toàn văn đọc được, vector và lịch sử di chuyển. `tags.sqlite3` lưu nhãn thủ công. `folders.sqlite3` lưu cấu trúc và mô tả. Đổi phạm vi vẫn giữ dữ liệu cũ. Dừng ứng dụng trước khi sao lưu ba tệp này và `desktop.sqlite3` nếu có. Yêu thích, lịch sử mở và lịch sử truy vấn nằm trong `index.sqlite3`. Sao lưu tài liệu gốc riêng.
- Hỗ trợ TXT, Markdown UTF-8, PDF có lớp chữ và các đoạn, bảng trong DOCX. Tìm theo tên hoặc đường dẫn với tệp chưa có nội dung. Chưa có OCR cho bản quét chỉ chứa ảnh.
- Mỗi truy vấn semantic nạp E5 để mã hóa câu hỏi và duyệt các vector còn hiệu lực. CLI trả về tài liệu và trích đoạn. Dùng `llm chat` khi muốn trò chuyện với Qwen và `rag ask` khi cần tra cứu tài liệu.

### Kiểm thử

```powershell
& $python -m unittest discover -s tests/unit -p "test_sprint*.py" -v
```

Xem [lịch sử thay đổi](CHANGELOG.md) và [ghi chú phát hành v1.0.0](docs/reports/RELEASE_v1.0.0.md).
