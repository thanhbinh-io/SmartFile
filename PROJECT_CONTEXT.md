# SmartFile — Bối cảnh dự án

> **Mục đích tài liệu:** Ghi lại mục tiêu, phạm vi, nguyên tắc thiết kế và các quyết định kỹ thuật cốt lõi của SmartFile. Tài liệu này mô tả **định hướng thiết kế**, không phải danh sách tính năng đã hoàn thiện.

## 1. Tổng quan & Bài toán người dùng

**SmartFile** là dự án quản lý tài liệu cá nhân chạy cục bộ trên máy tính, giúp người dùng **lưu file theo cách họ tự tổ chức và tìm lại tài liệu ngay cả khi chỉ nhớ nội dung**.

Trong thực tế, tài liệu học tập, báo cáo thực tập và tài liệu dự án thường nằm rải rác ở nhiều thư mục, trong khi một file có thể thuộc nhiều chủ đề cùng lúc. Chẳng hạn, một bài tập về *Scrum* vừa thuộc đợt thực tập, vừa là tài liệu ôn tập về *Agile*.

Người dùng muốn giữ file ở đúng vị trí mình chọn nhưng vẫn tìm lại được theo nhiều góc nhìn khác nhau. Vì vậy, thiết kế cốt lõi của SmartFile là tách biệt:
- **Nơi lưu file (Storage):** Vị trí vật lý duy nhất của bản gốc trong cây thư mục do người dùng quyết định.
- **Những cách tìm ra file (Discovery):** Tên file, đường dẫn, từ khóa, nhãn (tags), tìm kiếm ngữ nghĩa và hỏi đáp có dẫn nguồn.

## 2. Trải nghiệm mong muốn

| Khi người dùng muốn… | SmartFile nên… |
| :--- | :--- |
| Lưu một tài liệu mới | Đề xuất vị trí trong cấu trúc do người dùng quy định, kèm lý do ngắn gọn để họ duyệt hoặc sửa. |
| Tìm *"báo cáo thực tập tuần 3"* | Ưu tiên khớp tên file, đường dẫn và từ khóa. Hiển thị vị trí để mở đúng bản gốc. |
| Tìm *"cách nhóm điều chỉnh công việc sau phản hồi"* | Tìm cả những đoạn nói về *Feedback Loop* dù câu chữ khác truy vấn. Hiển thị đoạn trích để người dùng tự kiểm tra. |
| Hỏi *"Tài liệu của tôi phân biệt Verification và Validation thế nào?"* | Tổng hợp từ các đoạn liên quan, dẫn nguồn cụ thể (tài liệu/đoạn trích) và nói rõ khi tài liệu thiếu thông tin. |

> *Lưu ý:* Các tình huống trên là mục tiêu thiết kế để định hướng kiến trúc và đánh giá, không xác nhận tính năng đã được triển khai.

## 3. Phạm vi dự án

### Trong phạm vi (In-scope)
- Quản lý và truy xuất tài liệu cá nhân cục bộ trên máy tính Windows (ưu tiên tài liệu dạng văn bản/học tập như Markdown, văn bản thuần, PDF, tài liệu văn phòng).
- Theo dõi thay đổi tệp tin để giữ chỉ mục tìm kiếm đồng bộ với bản gốc.
- Gợi ý sắp xếp/gắn nhãn có sự xác nhận của người dùng (human-in-the-loop).
- Kết hợp tìm kiếm từ khóa, tìm kiếm ngữ nghĩa và hỏi đáp có dẫn nguồn (RAG).
- Thực nghiệm và đo lường hiệu năng LLM cục bộ trên phần cứng giới hạn.

### Ngoài phạm vi ở giai đoạn hiện tại (Out-of-scope)
- Tự động đổi tên, di chuyển hoặc xóa bản gốc mà không có xác nhận của người dùng.
- Đồng bộ đám mây đa thiết bị hoặc cộng tác nhiều người dùng.
- Gửi dữ liệu tài liệu cá nhân lên dịch vụ bên ngoài theo mặc định.

## 4. Nguyên tắc thiết kế

1. **Người dùng quyết định cách sắp xếp.** AI chỉ đóng vai trò gợi ý thư mục, tên gọi và nhãn. Mọi thao tác làm thay đổi bản gốc (đổi tên, di chuyển, xóa) đều cần xác nhận rõ ràng.
2. **Bản gốc là nguồn đối chiếu duy nhất (Source of Truth).** Nhãn, bản tóm tắt, metadata và chỉ mục tìm kiếm (như SQLite/ChromaDB) đều là dữ liệu phái sinh có thể tái tạo từ bản gốc. Khi file thay đổi (thêm, sửa, di chuyển, xóa), hệ thống cần ghi nhận và cập nhật chỉ mục tương ứng.
3. **Ưu tiên xử lý tại máy (Local-first & Privacy).** Tài liệu cá nhân (`data/raw/`, `data/processed/`), cơ sở dữ liệu chỉ mục, mô hình AI (`models/`) và log hoạt động được tách biệt hoàn toàn khỏi mã nguồn chia sẻ (qua `.gitignore`). Chỉ gửi nội dung ra dịch vụ bên ngoài khi người dùng chủ động đồng ý.
4. **Chọn đúng công cụ tìm theo nhu cầu.** Không lạm dụng LLM cho mọi tác vụ:
   - Nhớ tên, đường dẫn hoặc từ khóa chính xác → **Tìm theo từ khóa / metadata**.
   - Chỉ nhớ ý hoặc khái niệm gần nghĩa → **Tìm kiếm ngữ nghĩa (Semantic Search)**.
   - Cần phân loại, gợi ý sắp xếp, tóm tắt hoặc tổng hợp câu trả lời → **LLM cục bộ**.

## 5. Vai trò của LLM, Thực nghiệm & Ràng buộc phần cứng

Bên cạnh mục tiêu sản phẩm, SmartFile là dự án học cách **đánh giá LLM dựa trên dữ liệu đo đạc thực tế** thay vì cảm tính. Ba Notebook thực nghiệm được thiết kế để trả lời trực tiếp các câu hỏi ảnh hưởng đến kiến trúc SmartFile:

| Thực nghiệm (Notebook) | Câu hỏi cần trả lời cho SmartFile | Ảnh hưởng đến thiết kế |
| :--- | :--- | :--- |
| **1. Tokenization và hiệu năng** | Với tài liệu tiếng Việt và tiếng Anh có nội dung tương đương, mô hình cần bao nhiêu token và mất bao lâu để xử lý? | Xác định kích thước đoạn cắt (chunk size), ngân sách context và độ trễ chấp nhận được cho tiếng Việt. |
| **2. Temperature và Top-p** | Cấu hình sinh văn bản nào cho kết quả phân loại/gợi ý ổn định khi lặp lại cùng một yêu cầu? | Chọn bộ tham số giải mã cho tác vụ phân loại, gắn nhãn và gợi ý thư mục ít dao động. |
| **3. Context Window và Hallucination** | Khi thay đổi độ dài hoặc mức độ liên quan của tài liệu tham chiếu, mô hình trả lời chính xác đến đâu và có thừa nhận khi thiếu dữ kiện không? | Thiết kế ngưỡng truy hồi (retrieval), định dạng prompt có dẫn nguồn và cơ chế từ chối khi thiếu thông tin. |

### Môi trường mục tiêu & Mô hình tham chiếu

| Thành phần | Cấu hình / Lựa chọn |
| :--- | :--- |
| **Hệ điều hành** | Windows |
| **Python** | 3.12 (`3.12.10`) |
| **Bộ nhớ hệ thống (RAM)** | ~20 GB |
| **GPU / VRAM** | NVIDIA RTX 2050 — 4 GB VRAM |
| **Mô hình tham chiếu** | `Qwen/Qwen2.5-0.5B-Instruct` |
| **Thư viện thực nghiệm** | Hugging Face `transformers` + PyTorch (CUDA) |

- **Lý do chọn mô hình tham chiếu:** `Qwen/Qwen2.5-0.5B-Instruct` có kích thước nhỏ, phù hợp với giới hạn 4 GB VRAM để chạy thử nghiệm lặp lại nhanh, quan sát trực tiếp tokenizer và điều chỉnh tham số sinh văn bản.
- **Quyết định mở:** Mô hình dùng cho ứng dụng thực tế sẽ được quyết định sau khi có kết quả đo lường về chất lượng tiếng Việt, độ trễ và mức tiêu thụ VRAM/RAM (bao gồm cả phương án lượng tử hóa nếu cần).

## 6. Tiêu chí đánh giá giá trị sản phẩm

| Trụ cột giá trị | Cách đo lường & Kiểm chứng |
| :--- | :--- |
| **Tìm đúng và nhanh** | Với tập truy vấn đã biết đáp án (ground truth), đo thời gian phản hồi và tỷ lệ truy vấn có tài liệu đúng nằm trong **Top-5** kết quả đầu tiên. |
| **Sắp xếp đúng ý người dùng** | Đo tỷ lệ đề xuất vị trí lưu / nhãn được người dùng **chấp nhận nguyên trạng** mà không cần chỉnh sửa. |
| **Trả lời có căn cứ** | Đối chiếu câu trả lời với đoạn trích gốc (tính trung thực/dẫn nguồn) và kiểm tra riêng tập câu hỏi **thiếu dữ kiện** để đảm bảo hệ thống không bịa thông tin. |

## 7. Trạng thái hiện tại & Tài liệu liên quan

- **Trạng thái v1.0.0** — Ứng dụng Windows có cấu hình Core và AI. Người dùng chọn thư mục trọng số Qwen và E5 riêng.
- **Trạng thái v0.9.2** — Đang kiểm thử hồi quy sau QA vòng 2. Nhãn cũ được giữ riêng khi có xung đột lúc đồng bộ đổi hoa/thường. [Kiểm tra trước bản ứng viên](docs/reports/RELEASE_v0.9.2.md).
- **Trạng thái v0.9.1** — Bản thử nghiệm sau QA vòng 1. Đã bổ sung kiểm thử hồi quy cho đồng bộ, nhận diện tệp, hoàn tác và RAG. Cần kiểm tra lại trên Windows trước v1.0.0. [Kế hoạch kiểm tra](docs/reports/RELEASE_v0.9.1.md).
- **Trạng thái v0.9.0** — Thư viện có bảng tổng quan, đánh dấu yêu thích và lịch sử theo từng thư mục gốc. Giao diện lưu thiết bị AI và tùy chọn riêng tư trên máy. Người dùng có thể ngừng ghi hoặc xóa lịch sử mà vẫn giữ các đánh dấu. [Báo cáo](docs/reports/RELEASE_v0.9.0.md).
- **Trạng thái v0.8.0** — Tách bản trùng theo byte khỏi tài liệu có văn bản tương tự. Người dùng chọn bản trùng cần chuyển và xác nhận đường dẫn. Tài liệu gần giống chỉ hỗ trợ đối chiếu. [Báo cáo](docs/reports/RELEASE_v0.8.0.md).
- **Trạng thái v0.7.0** — Người dùng lưu cấu trúc riêng cho từng thư viện và duyệt tên cùng đường dẫn trước khi chuyển tệp. Khi chuyển, SmartFile giữ mã tệp và cập nhật nhãn theo đường dẫn mới. Cấu trúc, nhãn thủ công và lịch sử thao tác cần được sao lưu riêng vì không thể khôi phục đầy đủ bằng cách quét tài liệu. [Báo cáo v0.7.0](docs/reports/RELEASE_v0.7.0.md).
- **Trạng thái v0.6.0** — Giao diện Tkinter và CLI dùng chung các dịch vụ tìm kiếm, nhãn và AI cục bộ. Tóm tắt và phân loại dùng tệp đã chọn. Hỏi đáp truy hồi từ thư mục đang hoạt động. Người dùng kiểm tra nguồn và quyết định nhãn nào được ghi. [Báo cáo v0.6.0](docs/reports/RELEASE_v0.6.0.md).
- **Trạng thái v0.5.0** — SmartFile hỗ trợ hỏi đáp cục bộ trên các đoạn đã lập chỉ mục. Hệ thống đối chiếu bản gốc và hiển thị nguồn theo từng câu hỏi. Người dùng có thể xem ngữ cảnh, kiểm tra bằng chứng và đánh giá độc lập khả năng tìm tệp, trả lời và từ chối. [Báo cáo v0.5.0](docs/reports/RELEASE_v0.5.0.md).
- **Trạng thái v0.4.0** — E5 xếp hạng đoạn tài liệu, còn Qwen2.5-0.5B-Instruct xử lý hội thoại, viết bản nháp và gợi ý từ khóa tại máy. CLI ưu tiên trích đoạn để người dùng kiểm tra, chỉ hiện bản viết lại khi yêu cầu. Phân loại kết hợp quy tắc với từ khóa có trong tài liệu. Người dùng chọn và xác nhận từng nhóm nhãn trước khi lưu. Nhãn thủ công vẫn được giữ riêng khỏi chỉ mục có thể tái tạo. Hỏi đáp trên kho tài liệu có dẫn nguồn thuộc giai đoạn tiếp theo. [Báo cáo v0.4.0](docs/reports/RELEASE_v0.4.0.md).
- **Trạng thái v0.3.0** — SmartFile hỗ trợ tìm theo nghĩa và tìm kết hợp trên thư mục đang chọn. Mô hình `intfloat/multilingual-e5-small` mã hóa câu hỏi và đoạn tài liệu thành vector 384 chiều. SQLite giữ vector, vị trí đoạn và phiên bản cấu hình. Sau khi scan hoặc watch ghi nhận thay đổi, người dùng chạy `vector build` để cập nhật. Nhãn thủ công vẫn nằm trong cơ sở dữ liệu riêng. Kết quả dẫn đến tài liệu và đoạn trích. Qwen vẫn dùng cho thực nghiệm, chưa tham gia sinh câu trả lời trong CLI. [Báo cáo v0.3.0](docs/reports/RELEASE_v0.3.0.md).
- **Trạng thái v0.2.0** — CLI đọc PDF có lớp chữ và DOCX, quản lý nhãn thủ công, lọc theo từ khóa, định dạng, nhãn, ngày sửa và dung lượng. Chỉ mục nội dung và nhãn được lưu trong hai cơ sở dữ liệu riêng để có thể xây lại chỉ mục mà vẫn giữ nhãn theo đường dẫn. Sau khi di chuyển tệp, người dùng có thể liên kết lại nhãn bằng `tag rebind`. [Báo cáo v0.2.0](docs/reports/RELEASE_v0.2.0.md).
- **Trạng thái v0.1.0 (17/12/2026)** — Đã hợp nhất ba Sprint vào main. CLI hỗ trợ quét thư mục, tìm theo tên, đường dẫn và nội dung TXT/Markdown UTF-8, mở tài liệu và theo dõi thay đổi bằng watchdog. SQLite lưu chỉ mục cục bộ. Ba notebook AI đã được thực nghiệm riêng. Tìm ngữ nghĩa, gợi ý bằng LLM và hỏi đáp có dẫn nguồn vẫn thuộc lộ trình. Xem [báo cáo kiểm thử](docs/reports/RELEASE_v0.1.0.md).
- **Mốc ban đầu:** Khởi tạo nền tảng dự án (cấu trúc thư mục, phân tách dữ liệu cá nhân trong `.gitignore`, nguyên mẫu theo dõi thay đổi file bằng `watchdog` tại `scripts/file_watcher.py`, chuẩn bị môi trường PyTorch CUDA và 3 Notebook thực nghiệm).
- **Tài liệu liên quan:**
  - `README.md` — Giới thiệu nhanh và điều hướng dự án.
  - `PROJECT_STRUCTURE.md` — Quy hoạch cấu trúc thư mục và vai trò từng thành phần.
  - `WORKLOG.md` — Nhật ký tiến độ và kiến thức tích lũy theo ngày.

---
*Quy ước bảo trì: Chỉ cập nhật tài liệu này khi mục tiêu, phạm vi, nguyên tắc thiết kế hoặc quyết định kỹ thuật quan trọng thay đổi.*
