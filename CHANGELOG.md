# SmartFile — Lịch sử thay đổi

## [1.0.0] — 24/12/2026

- Đóng gói SmartFile AI cho Windows và bổ sung dữ liệu kernels cần thiết khi nạp Qwen.
- Tách thư mục trọng số khỏi bộ cài. Xem [hướng dẫn](docs/reports/RELEASE_v1.0.0.md).

## [1.0.0-rc.1] — Bản ứng viên

- Hạn chế nhầm tháng trong tên thư mục với thời điểm gửi báo cáo. Yêu cầu PyTorch nhả cache CUDA không dùng sau khi giải phóng mô hình chat.
- Thêm phiên bản tập trung, biểu tượng, mục Giới thiệu, cấu hình thư mục mô hình và hướng dẫn dựng ứng dụng bằng PyInstaller và Inno Setup 6.

## [0.9.2] — Chờ QA vòng 3

- Kiểm tra lượt chọn thư viện khi watcher bắt đầu, kể cả sau lỗi khởi động.
- Tách nhãn cũ khi xung đột tên khác hoa/thường, bảo toàn các mục còn lại trong lần quét.
- Nạp lại mô tả của thư mục khác hoa/thường. Cải thiện kiểm tra thời gian, số lượng, đơn vị và câu trích.
- Thêm 11 bài kiểm thử tại tests/unit/test_sprint25.py.

## [0.9.1] — Đang kiểm thử

- Kiểm tra thư viện đang chọn khi đồng bộ nền, lưu nhận diện cho lần đổi hoa/thường và cho phép hoàn tác từng mục độc lập.
- Sửa bộ lọc định lượng và giữ ranh giới dòng PDF. Tách câu trích trực tiếp khỏi bản nháp Qwen.
- Bổ sung định vị theo ID, xử lý trạng thái khi đóng ứng dụng, màu tối và phím tắt. Giữ Qwen trong từng phiên chat.
- Áp dụng giới hạn đọc 64 MiB và hiển thị rõ khi chỉ có thông tin tệp. Xem [ghi chú kiểm thử](docs/reports/RELEASE_v0.9.1.md).

## [0.9.0]

- Mở trang Tổng quan để xem thống kê, biểu đồ định dạng và các tệp mới chỉnh sửa.
- Đánh dấu yêu thích, mở lại tài liệu gần đây và chạy lại truy vấn. Tìm theo tên hoặc đường dẫn bằng Ctrl+K.
- Chọn giao diện sáng hoặc tối, thiết bị AI, lịch sử cục bộ và theo dõi RAM, GPU, VRAM. [Hướng dẫn](docs/reports/RELEASE_v0.9.0.md).

## [0.8.0]

- Tìm tệp trùng theo dung lượng và SHA-256. Tổng hợp dung lượng bản dư và xuất CSV.
- Đối chiếu văn bản theo cụm từ, chọn ngưỡng giống nhau và xem khác biệt.
- Duyệt nhiều bản trùng, chuyển vào thư mục đã chọn và hoàn tác từng tệp. [Hướng dẫn](docs/reports/RELEASE_v0.8.0.md).

## [0.7.0]

### Sắp xếp tài liệu theo cấu trúc cá nhân

- Tạo cấu trúc thư mục cho từng thư viện và mô tả loại tài liệu phù hợp.
- Xem tên tệp và tối đa ba vị trí đề xuất kèm lý do. Chọn Qwen và E5 cục bộ hoặc dùng quy tắc.
- Chỉnh tên và chọn thư mục trước khi xác nhận. SmartFile giữ mã tệp và cập nhật nhãn khi di chuyển.
- Xem lịch sử và hoàn tác lần chuyển gần nhất nếu tệp vẫn nguyên vẹn và vị trí cũ còn trống.

### Nâng cấp từ v0.6.0

Dùng lại môi trường Python và các mô hình hiện có. Mở `python scripts/smartfile_gui.py`. Nên thử với bản sao trước vì thao tác xác nhận sẽ di chuyển tệp thật. Chỉ hỗ trợ di chuyển trong cùng thư viện và cùng hệ thống tệp.

[Báo cáo v0.7.0](docs/reports/RELEASE_v0.7.0.md).

## [0.6.0]

### Giao diện desktop và trợ lý cục bộ

- Mở thư viện bằng `python scripts/smartfile_gui.py`. Quét thư mục, tìm kiếm, đọc đoạn trích và mở tệp từ cửa sổ chính.
- Lọc theo loại tệp, nhãn, dung lượng và ngày sửa. Cập nhật vector, tìm theo ngữ nghĩa hoặc kết hợp với từ khóa.
- Hỏi tài liệu có dẫn nguồn, tóm tắt, duyệt gợi ý nhãn và trò chuyện với Qwen. Chọn thiết bị xử lý trong cửa sổ trợ lý.

### Nâng cấp từ 0.5.0

Dùng lại môi trường Python có Tkinter, mô hình và kho dữ liệu hiện tại. GUI và CLI cùng thay đổi phạm vi khi quét thư mục mới. Xem [báo cáo v0.6.0](docs/reports/RELEASE_v0.6.0.md).

## [0.5.0]

### Hỏi đáp có nguồn

- `rag context` truy hồi các đoạn liên quan, hiển thị mã nguồn, đường dẫn, điểm và số token đầu vào.
- `rag ask` trả lời từ bảng phân công hoặc đối chiếu bản nháp Qwen với câu trích. Nếu thiếu bằng chứng, CLI báo rõ hoặc đưa đoạn liên quan để người dùng xem lại.
- `rag evaluate` chạy sáu câu hỏi mẫu trên chỉ mục tạm và có thể ghi CSV mới.

### Giới hạn

Bộ mẫu có ba câu có đáp án. Trên CPU Linux, SmartFile xếp đúng tệp đầu tiên cả ba lần nhưng chỉ trả lời đúng kèm nguồn một lần. Xem [báo cáo v0.5.0](docs/reports/RELEASE_v0.5.0.md).

## [0.4.0]

### Bổ sung

- Chạy Qwen cục bộ cho từng câu hỏi hoặc phiên hội thoại ngắn. Hỗ trợ CPU, CUDA và bộ nhớ đệm từ Notebook 01.
- Tóm tắt theo mã tệp. Trình bày đoạn trích và tùy chọn xem thêm bản nháp Qwen với `--rewrite`.
- Phân loại, đề xuất nhãn có đoạn trích và dùng lại nhãn đã có. Lệnh `classify` chỉ ghi khi người dùng thêm `--apply`, chọn nhãn và xác nhận.

### Nâng cấp từ 0.3.0

Giữ chỉ mục, vector và nhãn hiện tại. Dùng `llm status` để kiểm tra Qwen trước khi tải. Bản nháp có thể thêm thông tin ngoài tài liệu. Chat chưa truy hồi tài liệu để trả lời có dẫn nguồn. Xem [hướng dẫn](README.md) và [báo cáo kiểm thử](docs/reports/RELEASE_v0.4.0.md).

## [0.3.0]

### Bổ sung

- Tìm theo nghĩa bằng E5 đa ngôn ngữ. Lệnh `semantic` trả về đoạn khớp nhất của mỗi tệp và đường dẫn tới bản gốc.
- Kết hợp cosine và mức khớp từ bằng `--hybrid`. Giới hạn số tệp, đặt ngưỡng điểm hoặc lọc theo định dạng và nhãn.
- Thêm `vector build`, `vector status` và `vector show`. SQLite lưu vector theo đoạn. Các đoạn cũ bị ẩn khi chỉ mục ghi nhận nội dung đổi.

### Nâng cấp từ 0.2.0

Giữ lại chỉ mục và nhãn. Cài các thư viện embedding còn thiếu, tải E5 một lần rồi chạy `vector build`. Sau mỗi đợt thay đổi tệp, cập nhật chỉ mục bằng scan hoặc watch trước khi chạy lại build. Xem [hướng dẫn](README.md) và [kết quả kiểm thử](docs/reports/RELEASE_v0.3.0.md).

## [0.2.0]

### Bổ sung

- Tìm trong PDF có lớp chữ và văn bản, bảng của DOCX. Khi không trích xuất được nội dung, vẫn có thể tìm theo tên và đường dẫn.
- Gắn nhiều nhãn cho tệp, tìm theo giao các nhãn, thống kê và liên kết lại nhãn khi đường dẫn đổi.
- Lọc theo loại tệp, dung lượng và ngày sửa. Sắp xếp theo mức khớp, tên, dung lượng hoặc thời gian. Hỗ trợ giới hạn kết quả và hiển thị chi tiết.

### Nâng cấp từ 0.1.0

Dừng watch, cài thư viện trong `requirements-documents.txt` và quét lại thư mục cần tìm. Giữ nguyên chỉ mục hiện có. Xem [hướng dẫn](README.md) và [báo cáo kiểm thử](docs/reports/RELEASE_v0.2.0.md).

## [0.1.0]

### Chức năng

- Quét cây thư mục, xem trước danh sách và lập chỉ mục SQLite theo đường dẫn.
- Tìm kiếm tiếng Việt trong tên, đường dẫn và nội dung TXT hoặc Markdown UTF-8. Hiển thị đoạn trích và mở tệp hoặc thư mục chứa tệp từ mã kết quả.
- Tự cập nhật khi tạo, sửa, đổi tên, di chuyển hoặc xóa tệp trong khi lệnh watch hoạt động. Thử kết nối lại nếu thư mục tạm mất kết nối.

### Giới hạn

- Chỉ một thư mục gốc đang được chọn. Nội dung đã lập chỉ mục được lưu cục bộ dưới dạng văn bản đọc được.
- Chưa tìm trong nội dung PDF hay Word. Tìm kiếm ngữ nghĩa và hỏi đáp AI chưa có trong CLI.
- [Kết quả kiểm thử và giới hạn xác minh trên Windows](docs/reports/RELEASE_v0.1.0.md).
