# SmartFile — Cấu trúc dự án

> Các đường dẫn dưới đây tính từ thư mục gốc `D:\Projects\SmartFile`. Dùng tài liệu này để chọn nơi đặt file, tra cứu trách nhiệm của từng thư mục và tuân thủ quy ước đặt tên.
>
> **Tài liệu liên quan:** [README.md](./README.md) (cài đặt & cách chạy) · [PROJECT_CONTEXT.md](./PROJECT_CONTEXT.md) (bối cảnh & nguyên tắc thiết kế) · [WORKLOG.md](./WORKLOG.md) (nhật ký công việc).

## 1. Tra cứu nhanh

| Bạn đang làm gì? | Nơi lưu |
| :--- | :--- |
| Ghi chú kiến thức về token | `docs/theory/` |
| Thử nghiệm cách mô hình tách token | `notebooks/01_LLM_Local_Tokenization.ipynb` |
| Viết hàm đếm token dùng chung | `src/smartfile/llm/` |
| Kiểm tra hàm đếm token | `tests/unit/` |
| Lưu bảng số liệu, biểu đồ và ảnh chụp màn hình | Lần lượt trong `experiments/results/`, `experiments/figures/` và `experiments/evidence/` |
| Viết báo cáo diễn giải kết quả | `docs/reports/` |
| Điều chỉnh tham số mô hình / thực nghiệm | `configs/` |

## 2. Cây thư mục làm việc

```text
SmartFile/
├── .gitignore
├── .venv/
├── PROJECT_CONTEXT.md
├── PROJECT_STRUCTURE.md
├── README.md
├── WORKLOG.md
├── requirements.txt
├── configs/
│   ├── experiment_config.yaml
│   ├── generation_config.yaml
│   └── model_config.yaml
├── data/
│   ├── processed/
│   ├── raw/
│   └── samples/
├── docs/
│   ├── architecture/
│   ├── reports/
│   ├── requirements/
│   └── theory/
├── experiments/
│   ├── evidence/
│   ├── figures/
│   ├── logs/
│   │   └── activity.log
│   └── results/
├── models/
├── notebooks/
│   ├── 01_LLM_Local_Tokenization.ipynb
│   ├── 02_Temperature_TopP_Experiment.ipynb
│   └── 03_Context_Window_Hallucination.ipynb
├── scripts/
│   └── file_watcher.py
├── src/
│   └── smartfile/
│       ├── __init__.py
│       ├── embeddings/
│       │   └── __init__.py
│       ├── llm/
│       │   └── __init__.py
│       ├── rag/
│       │   └── __init__.py
│       ├── retrieval/
│       │   └── __init__.py
│       └── utils/
│           └── __init__.py
└── tests/
    ├── conftest.py
    ├── e2e/
    ├── fixtures/
    ├── integration/
    └── unit/
```

## 3. Thư mục gốc

| Đường dẫn | Vai trò |
| :--- | :--- |
| `README.md` | Giới thiệu dự án, hướng dẫn cài đặt và cách chạy nhanh. |
| `PROJECT_CONTEXT.md` | Bối cảnh, mục tiêu, phạm vi, nguyên tắc thiết kế và tiêu chí đánh giá. |
| `PROJECT_STRUCTURE.md` | Bản đồ thư mục, trách nhiệm từng thành phần và quy ước đặt tên. |
| `WORKLOG.md` | Nhật ký theo ngày về công việc đã làm, lỗi gặp phải, cách xử lý và bài học. |
| `requirements.txt` | Danh sách thư viện Python và phiên bản để tái tạo môi trường. |
| `.gitignore` | Quy tắc Git bỏ qua dữ liệu cá nhân, mô hình, log và các file sinh tự động. |
| `.venv/` | Môi trường ảo Python cục bộ của dự án (không đưa lên Git, có thể tạo lại trên máy khác). |

## 4. Mã nguồn và chương trình thực thi

Trong `src/smartfile/`, sáu file `__init__.py` đánh dấu package chính và năm package con (có thể để trống). Khi phát triển chức năng, phân chia mã nguồn theo trách nhiệm sau:

| Vị trí | Mã nguồn thuộc về đây |
| :--- | :--- |
| `src/smartfile/llm/` | Tải mô hình, mã hóa văn bản thành token và sinh câu trả lời. |
| `src/smartfile/embeddings/` | Chuyển câu hỏi và đoạn tài liệu thành vector để so sánh ngữ nghĩa. |
| `src/smartfile/retrieval/` | Tìm, xếp hạng và trả về các đoạn liên quan kèm vị trí nguồn. |
| `src/smartfile/rag/` | Kết hợp đoạn trích với câu hỏi, gọi LLM và gắn dẫn nguồn cho câu trả lời. |
| `src/smartfile/utils/` | Hàm dùng chung cho nhiều module (ví dụ: xử lý đường dẫn, đọc cấu hình). |
| `scripts/file_watcher.py` | Chương trình chạy trực tiếp (`watchdog`) để theo dõi sự kiện tạo, sửa, di chuyển và xóa file/thư mục. |

## 5. Kiểm thử

| Vị trí | Nội dung |
| :--- | :--- |
| `tests/conftest.py` | Khai báo các fixture và thiết lập dùng chung cho `pytest`. |
| `tests/fixtures/` | Dữ liệu mẫu kiểm thử có đầu vào và kết quả kỳ vọng rõ ràng. |
| `tests/unit/` | Kiểm tra từng hàm hoặc thành phần độc lập. |
| `tests/integration/` | Kiểm tra nhiều thành phần phối hợp (ví dụ: đọc tài liệu rồi tạo vector). |
| `tests/e2e/` | Kiểm tra trọn quy trình người dùng (ví dụ: thêm tài liệu rồi tìm lại). |

## 6. Notebook và cấu hình

| Đường dẫn | Nội dung dự kiến |
| :--- | :--- |
| `notebooks/01_LLM_Local_Tokenization.ipynb` | Tách token tiếng Việt và tiếng Anh, sinh văn bản và đo hiệu năng. |
| `notebooks/02_Temperature_TopP_Experiment.ipynb` | Thay đổi `temperature` và `top_p`, so sánh độ ổn định kết quả qua nhiều lượt chạy. |
| `notebooks/03_Context_Window_Hallucination.ipynb` | Thay đổi ngữ cảnh tham chiếu và đối chiếu câu trả lời với đáp án gốc (bao gồm trường hợp thiếu dữ kiện). |
| `configs/model_config.yaml` | Tên mô hình, thiết bị (`cuda`/`cpu`), kiểu dữ liệu và đường dẫn bộ nhớ đệm. |
| `configs/generation_config.yaml` | Giới hạn token đầu ra và tham số lấy mẫu (`temperature`, `top_p`, ...). |
| `configs/experiment_config.yaml` | Seed, số lượt lặp và đường dẫn lưu kết quả thực nghiệm. |

## 7. Dữ liệu, kết quả và tài liệu

| Đường dẫn | Quy ước lưu trữ | Theo dõi trên Git |
| :--- | :--- | :--- |
| `data/raw/` | Dữ liệu gốc dùng trong thực nghiệm. Giữ nguyên bản đầu vào. | Bỏ qua (`.gitignore`) |
| `data/processed/` | Văn bản đã trích xuất, làm sạch hoặc chia đoạn từ dữ liệu gốc. | Bỏ qua (`.gitignore`) |
| `data/samples/` | Dữ liệu minh họa cho Notebook hoặc bản chạy thử (ưu tiên dữ liệu giả lập). | Có thể đưa lên Git |
| `models/` | Trọng số và bộ nhớ đệm mô hình khi cấu hình lưu cục bộ tại đây. | Bỏ qua (`.gitignore`) |
| `experiments/results/` | Số liệu từng lượt chạy ở dạng `CSV` hoặc `JSON`. | Có thể đưa lên Git |
| `experiments/figures/` | Biểu đồ sinh từ số liệu thực nghiệm. | Có thể đưa lên Git |
| `experiments/evidence/` | Ảnh chụp màn hình minh chứng cho báo cáo. | Có thể đưa lên Git |
| `experiments/logs/` | Nhật ký do chương trình sinh ra (`watchdog` ghi vào `activity.log`). | Bỏ qua (`.gitignore`) |
| `docs/theory/` | Ghi chú kiến thức và tài liệu tham khảo. | Có thể đưa lên Git |
| `docs/requirements/` | Yêu cầu chức năng, câu chuyện người dùng và tiêu chí nghiệm thu. | Có thể đưa lên Git |
| `docs/architecture/` | Sơ đồ thành phần, luồng dữ liệu và thiết kế kỹ thuật. | Có thể đưa lên Git |
| `docs/reports/` | Báo cáo tổng hợp và kết luận từ thực nghiệm. | Có thể đưa lên Git |

## 8. Quy ước đặt tên và chia sẻ

- **Module Python & kiểm thử:** Dùng chữ thường và dấu gạch dưới (`snake_case`). Ví dụ: hàm dùng chung đặt trong `token_counter.py`, bài kiểm thử tương ứng đặt trong `test_token_counter.py`.
- **Notebook & sản phẩm thực nghiệm:** Đặt số thứ tự hai chữ số trước tên Notebook (`01_`, `02_`, `03_`). Giữ cùng tiền tố cho file kết quả và biểu đồ liên quan, ví dụ `01_token_counts.csv` và `01_token_counts.png`.
- **Đồng bộ với `.gitignore`:** Kiểm tra `.gitignore` mỗi khi thêm thư mục dữ liệu, chỉ mục (`*.db`, `chroma_db/`) hoặc bộ nhớ đệm mới. Lưu ý Git chỉ bỏ qua các file chưa được theo dõi, và thư mục trống sẽ không xuất hiện khi clone trừ khi bên trong có file được Git theo dõi (như `.gitkeep` hoặc mã nguồn).
- **Kiểm tra riêng tư trước khi chia sẻ:** Rà soát đầu ra (cell output) trong Notebook, dữ liệu trong `data/samples/`, ảnh chụp ở `experiments/evidence/` và báo cáo trong `docs/reports/` để tránh lộ thông tin cá nhân hoặc tài liệu nội bộ.

---
*Quy ước bảo trì: Cập nhật tài liệu này khi thêm/đổi tên thư mục cấp cao, thay đổi cấu trúc package trong `src/smartfile/` hoặc bổ sung quy ước lưu trữ mới.*
