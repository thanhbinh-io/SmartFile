# SmartFile — Nhật ký phát triển

> Ghi lại tiến độ theo ngày, các quyết định kỹ thuật, vấn đề gặp phải, cách xử lý và những việc còn mở.
>
> **Tài liệu liên quan:** [README.md](./README.md) · [PROJECT_CONTEXT.md](./PROJECT_CONTEXT.md) · [PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md).

---

## 15/12/2026 — Chọn môi trường và mô hình

### Công việc và quyết định
- Xác định mục tiêu học LLM qua 3 Notebook thực nghiệm và ứng dụng kiến thức vào việc sắp xếp, tìm lại tài liệu cá nhân.
- Kiểm tra phần cứng bằng PowerShell và `nvidia-smi`:
  - **CPU:** Intel Core i5-12450HX
  - **RAM:** 19,71 GB
  - **GPU:** NVIDIA RTX 2050 (4 GB VRAM)
- Xác nhận Python `3.12.10` đã cài sẵn trên máy bằng lệnh `py -3.12 --version`. Chọn phiên bản này cho môi trường riêng của SmartFile và giữ nguyên Python `3.15.2` mặc định của hệ thống.
- Tìm hiểu các khái niệm nền tảng để chọn LLM cục bộ (*Parameters*, *Tokenizer*, *Context Window*, *Quantization* và yêu cầu phần cứng).
- Chọn `Qwen/Qwen2.5-0.5B-Instruct` làm mô hình tham chiếu cho cả 3 Notebook: kích thước nhỏ giúp dành thêm VRAM cho quá trình sinh văn bản và dùng thống nhất một mô hình để dễ đối chiếu kết quả.

### Điều rút ra
- Dung lượng trọng số (weights) chỉ là một phần của bộ nhớ cần thiết khi chạy mô hình (còn bộ nhớ cho ngữ cảnh/KV cache và quá trình sinh văn bản).
- Kết quả `nvidia-smi` xác nhận trình điều khiển đã nhận GPU, nhưng khả năng thực thi trên GPU bằng PyTorch (CUDA) vẫn cần kiểm tra riêng.

---

## 16/12/2026 — Khởi tạo dự án và chuẩn bị thực nghiệm

### Kết quả
- Khởi tạo dự án tại `D:\Projects\SmartFile` với 9 thư mục chính (`configs/`, `data/`, `docs/`, `experiments/`, `models/`, `notebooks/`, `scripts/`, `src/`, `tests/`) và package `smartfile` trong `src/`.
- Tạo và kích hoạt môi trường ảo `.venv`; xác nhận Python `3.12.10` và `pip 25.0.1` thuộc đúng môi trường dự án.
- Cấu hình `.gitignore` để loại trừ môi trường ảo, dữ liệu cá nhân, mô hình AI, cơ sở dữ liệu chỉ mục và nhật ký. Đã kiểm tra nội dung bằng PowerShell (cần kiểm chứng thêm bằng Git thực tế).
- Cài đặt `watchdog` phiên bản `7.1.1` và xác nhận `requirements.txt` ghi nhận `watchdog==7.1.1`.
- Tạo `experiments/logs/` và viết mã theo dõi sự kiện hệ thống tệp tại `scripts/file_watcher.py` (tạm hoãn chạy thử để ưu tiên hoàn thiện cấu trúc và tài liệu dự án).
- Khởi tạo 3 file cấu hình YAML trong `configs/` (`model_config.yaml`, `generation_config.yaml`, `experiment_config.yaml`) và kiểm tra cây thư mục mã nguồn/kiểm thử bằng `tree /F`.
- Xác nhận 3 file Notebook đã có trong `notebooks/` (chưa chạy thực nghiệm hoặc thu thập số liệu).
- Hoàn thiện bộ tài liệu nền tảng: [README.md](./README.md), [PROJECT_CONTEXT.md](./PROJECT_CONTEXT.md), [PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md) và cập nhật nhật ký này.

### Vấn đề và cách xử lý

| Tình huống | Cách xử lý và kết quả |
| :--- | :--- |
| PowerShell báo thiếu `requirements.txt` khi đọc file | Chạy `python -m pip freeze \| Set-Content -Encoding ASCII requirements.txt`, sau đó đọc lại để xác nhận phiên bản `watchdog==7.1.1`. |
| Đóng PowerShell khi đang làm việc | Mở lại PowerShell, chuyển về thư mục gốc dự án và kích hoạt lại `.venv`; các thư viện đã cài vẫn giữ nguyên. |
| Khó tìm file theo dõi trong VS Code | Đối chiếu đường dẫn bằng `tree scripts /F`, mở đúng `scripts/file_watcher.py` và thêm mã nguồn. |

### Điều rút ra
- `watchdog` chỉ ghi nhận sự kiện trong thời gian chương trình đang chạy.
- Cần loại thư mục ghi log (`logs`) khỏi phạm vi xử lý trong `file_watcher.py` để tránh vòng lặp vô hạn (việc ghi vào `activity.log` lại kích hoạt chính trình xử lý sự kiện).

### Việc còn mở
- [ ] Đọc duyệt lại các file Markdown (`README.md`, `PROJECT_CONTEXT.md`, `PROJECT_STRUCTURE.md`, `WORKLOG.md`) với thư mục dự án và giữ lại ghi chú riêng nếu cần.
- [ ] Rà soát `.gitignore` bằng lệnh Git thực tế trước khi commit/đưa file vào Git.
- [ ] Cài đặt PyTorch hỗ trợ CUDA, kiểm tra nhận GPU và thiết lập Jupyter cho Notebook `01_LLM_Local_Tokenization.ipynb`.
- [ ] Kiểm thử `scripts/file_watcher.py` với đầy đủ thao tác (tạo, sửa, đổi tên, di chuyển, xóa file thử) và xác nhận thư mục `experiments/logs/` được bỏ qua đúng cách.

## 17/12/2026 — Chuẩn bị SmartFile v0.1.0

- Đối chiếu lịch sử Git. PR #3 bổ sung quét, tìm và mở tệp. PR #4 bổ sung tìm trong nội dung. PR #5 đồng bộ chỉ mục theo sự kiện, đã hợp nhất vào main tại `d3a2391`.
- Chạy 34 ca trên Windows trong 8,664 giây. 33 đạt, 1 bỏ qua, 0 thất bại và 0 lỗi. Bộ kiểm thử ghi nhận Observer thật hoạt động.
- Windows từ chối tạo liên kết tượng trưng với mã 1314. Cần kiểm tra lại ca liên kết trên môi trường Windows hỗ trợ thao tác này.
- Cập nhật hướng dẫn chạy CLI, phạm vi phiên bản và [báo cáo kiểm thử](docs/reports/RELEASE_v0.1.0.md).

## 17/12/2026 — Chuẩn bị SmartFile v0.2.0

- Sprint 4 mở rộng bộ đọc. Tìm “phản hồi” trong đoạn văn ở trang 2 của PDF và trong một ô bảng DOCX.
- Sprint 5 tách nhãn người dùng khỏi chỉ mục có thể tái tạo. Hai tệp cùng nhãn FPT, riêng báo cáo có nhãn Tuần 3.
- Sprint 6 kết hợp tìm kiếm với bộ lọc. Từ khóa “phản hồi”, định dạng PDF và nhãn FPT trả đúng BaoCao.pdf trên bộ mẫu đã gắn nhãn.
- Linux đạt 67/67 ca. Windows trả về `OK (skipped=1)`. [Báo cáo kiểm thử](docs/reports/RELEASE_v0.2.0.md).

## 18/12/2026 — Chuẩn bị SmartFile v0.3.0

- Sprint 7 dùng E5 cho sáu đoạn mẫu. Câu hỏi về rút kinh nghiệm không khớp nguyên cụm nhưng đưa Sprint Retrospective lên đầu.
- Sprint 8 tạo hai vector cho cặp PDF và DOCX. Chạy lại trên Windows tạo 0 vector mới, dùng lại cả 2.
- Sprint 9 so sánh thứ hạng. Câu hỏi về buổi trình diễn đưa BienBan.docx lên đầu khi chỉ dùng cosine. Tìm kết hợp đưa BaoCao.pdf lên đầu. Lọc PDF và FPT trả về đúng một tệp.
- Windows chạy 94 ca trong 19,249 giây, 93 đạt và 1 bỏ qua. Linux đạt 94/94. [Báo cáo và cách kiểm tra lại](docs/reports/RELEASE_v0.3.0.md).

## 18/12/2026 — Chuẩn bị SmartFile v0.4.0

- Sprint 10 tích hợp Qwen từ bộ nhớ đệm Notebook 01. Chạy thử chat trên RTX 2050 ở chế độ CUDA float16.
- Sprint 11 so sánh bản nháp với PDF và DOCX mẫu. Cả hai bản nháp đều có chi tiết thiếu căn cứ. Giữ phần trích nguyên văn làm mặc định.
- Sprint 12 phân loại hai tệp, gắn nhãn có xác nhận và tìm lại bằng nhãn “Phản hồi”. Có 10 nhãn phân biệt, 13 liên kết và 0 đường dẫn thiếu.
- Windows đạt 127/128 ca, bỏ qua 1 ca, không có lỗi. Linux đạt 128/128. [Báo cáo kiểm thử](docs/reports/RELEASE_v0.4.0.md).

## 19/12/2026 — Chuẩn bị SmartFile v0.5.0

- Sprint 13 truy hồi đoạn có dẫn nguồn và kiểm tra ngân sách đầu vào Qwen.
- Sprint 14 bổ sung hỏi đáp. SmartFile đọc được người phụ trách từ hàng tương ứng trong biên bản mẫu.
- Sprint 15 tách kết quả truy hồi, trả lời và từ chối. Đợt chạy CPU Linux tìm đúng Top-1 ở 3/3 câu có đáp án, trả lời đúng kèm nguồn 1/3 và từ chối đúng 3/3 câu thiếu dữ kiện.
- Bước tiếp theo là cải thiện trích câu từ văn bản và kiểm tra trên bộ câu hỏi độc lập. [Báo cáo kiểm thử](docs/reports/RELEASE_v0.5.0.md).

## 19/12/2026 — Chuẩn bị SmartFile v0.6.0

- Sprint 16 đưa danh sách tài liệu, tìm theo từ khóa và xem đoạn trích lên giao diện Tkinter.
- Sprint 17 thêm quét thư mục, bộ lọc, quản lý nhãn và tìm kiếm bằng E5. Thử truy vấn “ý kiến sau buổi trình diễn” trên hai tệp mẫu.
- Sprint 18 thêm cửa sổ trợ lý. Kiểm tra nguồn trong biên bản, phát hiện câu hỏi thiếu dữ kiện và thử xác nhận gắn nhãn trên dữ liệu tạm.
- Bộ kiểm thử trên Linux đạt 198/198. Chưa xác nhận bộ kiểm thử Sprint 18 trên Windows. [Báo cáo](docs/reports/RELEASE_v0.6.0.md).

## 19/12/2026 — Chuẩn bị SmartFile v0.7.0

- Sprint 19 bổ sung trình soạn cấu trúc thư mục và bước duyệt trước khi tạo.
- Sprint 20 thử xếp hạng với hai tài liệu mẫu. Thư mục báo cáo tuần và biên bản họp đều đứng đầu cho đúng tệp tương ứng.
- Sprint 21 kiểm tra thao tác hủy, chuyển và hoàn tác trên bản sao PDF có nhãn FPT. Xem [báo cáo kiểm thử](docs/reports/RELEASE_v0.7.0.md).

## 19/12/2026 — SmartFile v0.8.0

Gộp kiểm tra trùng, đối chiếu văn bản, báo cáo CSV và chuyển theo nhóm trong một bản cập nhật. Thử với sáu tệp mẫu và 13 kiểm thử mới. [Kết quả](docs/reports/RELEASE_v0.8.0.md).

## 19/12/2026 — Chuẩn bị SmartFile v0.9.0

Gộp bảng tổng quan, yêu thích, lịch sử, tìm nhanh, cài đặt và theo dõi tài nguyên. Bổ sung 18 ca kiểm thử. [Kịch bản kiểm tra](docs/reports/RELEASE_v0.9.0.md).

## 20/12/2026 — SmartFile v0.9.1, chuẩn bị QA vòng 2

Bổ sung 24 bài kiểm thử và cập nhật lớp lưu trữ, xử lý tài liệu, hỏi đáp và giao diện. Giữ nguyên CSV thực nghiệm cũ. Xem [phạm vi và các ca còn phải kiểm tra](docs/reports/RELEASE_v0.9.1.md).

## 21/12/2026 — Chuẩn bị SmartFile v0.9.2

Đã bổ sung 11 bài kiểm thử sau QA vòng 2. Đối chiếu lại watcher, khôi phục nhãn, mô tả thư mục và trích câu trả lời. Cần chạy lại trên Windows và CUDA trước khi quyết định phát hành.

## 23/12/2026 — SmartFile v1.0.0-rc.1

Xử lý phản hồi QA vòng 3. Bổ sung kiểm thử câu hỏi thời gian, bộ nhớ đệm, cấu hình mô hình, biểu tượng và quy trình dựng ứng dụng Windows. Còn kiểm thử thực tế trên Windows.

## 24/12/2026 — SmartFile v1.0.0

RC1 đã chạy Qwen trên CUDA và mở từ thư mục cài đặt. Giữ bản vá kernels trong quy trình đóng gói. Chuyển sang 1.0.0, bỏ qua QA Round 4.
