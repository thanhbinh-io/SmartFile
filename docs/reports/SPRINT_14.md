# Sprint 14 · Hỏi đáp có dẫn nguồn

## Cách dùng

Từ thư mục gốc SmartFile, giữ môi trường ảo và chỉ mục của Sprint 13. Nếu vừa sửa tài liệu bên ngoài SmartFile, quét lại đúng thư mục rồi chạy `vector build`. Dùng `rag context` khi cần xem toàn bộ ngữ cảnh trước khi hỏi.

```powershell
python scripts/smartfile_cli.py rag ask --help
python scripts/smartfile_cli.py rag ask "Ai chịu trách nhiệm tổng hợp phản hồi?" --stats
python scripts/smartfile_cli.py rag ask "Ai chịu trách nhiệm tổng hợp phản hồi?" --tag "Họp nhóm"
python scripts/smartfile_cli.py rag ask "Doanh thu của dự án là bao nhiêu?" --stats
```

Bộ lọc nhãn yêu cầu tài liệu đã được gắn nhãn tương ứng. Các tham số lọc, xếp hạng, thiết bị, số đoạn và ngân sách đầu vào giống Sprint 13. `--show-prompt` hiện dữ liệu đã chuẩn bị, kể cả khi SmartFile có thể trả lời trực tiếp từ bảng. `--max-new-tokens` giới hạn phần sinh của Qwen từ 1 đến 512 token, mặc định 128.

## Đọc kết quả

Với bộ mẫu Sprint 4, câu hỏi đầu khớp hàng “Tổng hợp phản hồi” trong bảng của BienBan.docx. Câu trả lời thu được trên CPU như sau.

> Nhóm kiểm thử chịu trách nhiệm tổng hợp phản hồi. [S1]

Mã [S1] trỏ đến đoạn 1 của BienBan.docx trong lần truy hồi này. Mã tệp trong SQLite có thể khác trên từng máy. Tên tệp, đường dẫn, số đoạn và đoạn trích xuất hiện ngay dưới câu trả lời. Số đoạn là thứ tự trong chỉ mục vector, không biểu thị số trang.

- Khi nhận ra bảng hai cột và tên nhiệm vụ khớp, SmartFile lấy người phụ trách từ cùng hàng. Nếu các hàng khớp ghi người phụ trách khác nhau, SmartFile liệt kê các nguồn cần kiểm tra. Nhánh này dùng E5 và tokenizer Qwen, bỏ qua bước nạp trọng số và sinh văn bản của Qwen.
- Với câu hỏi khác có nguồn, SmartFile gọi Qwen cục bộ. Chỉ hiển thị các câu trích khớp toàn câu trong nguồn được dẫn và có giao từ với câu hỏi. Nếu Qwen trả về đúng một câu nguyên văn thiếu mã và chỉ tìm thấy một lần, SmartFile ghi rõ mình đã đối chiếu và gắn mã.
- Bản nháp sai mã, bị cắt hoặc không khớp nguồn sẽ bị ẩn. SmartFile có thể hiện đoạn liên quan để đọc trực tiếp. Khi không có đủ căn cứ, kết luận chỉ áp dụng cho những đoạn đã truy hồi. Khi bộ lọc loại hết nguồn, lệnh không gọi Qwen.
- Trước khi in câu trả lời, SmartFile kiểm tra lại tệp và phạm vi đã lọc. Không thay đổi tệp, nhãn hoặc chỉ mục. Chỉ dẫn, văn bản và câu hỏi đều được xử lý tại máy. Hãy cân nhắc nội dung riêng tư trước khi chia sẻ ảnh terminal.

## Giới hạn

Cách đọc bảng dựa vào thứ tự các dòng trích xuất. Ô gộp, ô trống hoặc nhiều đoạn trong cùng ô có thể làm lệch thứ tự. Cần đối chiếu bảng gốc khi cấu trúc phức tạp. Phép so khớp câu và từ khóa có thể bỏ sót diễn đạt tương đương hoặc tìm đúng đoạn nhưng chưa trả lời trọn câu hỏi. Điểm truy hồi không biểu thị xác suất câu trả lời đúng.

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

157 kiểm thử đạt trên Linux, gồm 16 kiểm thử mới. Các ca mới dùng dữ liệu và mô hình giả lập để kiểm tra ánh xạ nguồn, bảng nhiều hàng, các nguồn mâu thuẫn, giới hạn sinh, thay đổi tệp hoặc nhãn và cách hiển thị CLI. Các lượt thử riêng dùng hai tài liệu mẫu, E5 và Qwen2.5-0.5B-Instruct trên CPU. Chưa kiểm tra GPU Windows.
