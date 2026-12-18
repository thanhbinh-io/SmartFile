# Sprint 7 · Tìm đoạn văn theo nghĩa với E5

## Mục tiêu

Khi chỉ nhớ ý, người dùng có thể diễn đạt khác với câu trong tài liệu. Thử dùng embedding để biểu diễn câu hỏi và từng đoạn văn bằng các vector rồi so sánh chúng. Mô hình E5 xếp hạng đoạn liên quan. Chưa cần chạy Qwen để sinh câu trả lời.

Bài thử dùng sáu đoạn mẫu trong `scripts/embedding_demo.py`. Tên chủ đề chỉ dùng để hiển thị. Chương trình không đọc tài liệu cá nhân, không mở SQLite và không thay đổi chức năng `smartfile_cli.py search`. Mỗi lần chạy sẽ tính lại các vector trong RAM.

## Chạy trên Windows

Dùng PowerShell ở thư mục gốc SmartFile với môi trường Python của Notebook 01. Các thư viện đã dùng để kiểm tra gồm PyTorch 2.9.1, Transformers 5.27.1 và huggingface-hub. Giữ bản PyTorch CUDA hiện có trên máy Windows.

```powershell
python scripts/embedding_demo.py --download
```

Lần đầu tải các tệp mô hình công khai từ Hugging Face vào `models/`, tổng dung lượng khoảng 493 MB. Không đưa thư mục này vào Git. Sau khi tải thành công, bỏ cờ tải để chỉ sử dụng các tệp cục bộ.

```powershell
python scripts/embedding_demo.py
python scripts/embedding_demo.py "Cách lấy chữ từ ảnh chụp trang sách"
python scripts/embedding_demo.py "Lưu bản dự phòng để tránh mất dữ liệu" --device cpu
```

Mặc định chọn CUDA nếu PyTorch nhận GPU, còn lại dùng CPU. Nếu GPU hết bộ nhớ, thử lại với `--device cpu`. Khi tải bị ngắt, chạy lại lệnh có `--download`.

## Cách đọc kết quả

Cột khớp nguyên cụm đếm số đoạn chứa toàn bộ truy vấn sau khi chuẩn hóa Unicode và chữ hoa thường. E5 mã hóa truy vấn với tiền tố `query: ` và nội dung với `passage: `. Mỗi vector có 384 chiều. Khi lấy trung bình các token, chương trình bỏ qua phần đệm rồi chuẩn hóa độ dài vector về 1. Tích vô hướng khi đó chính là độ tương đồng cosine. Các đoạn vượt 512 token tính cả tiền tố và token đặc biệt sẽ bị từ chối để tránh mất nội dung.

Kết quả quan sát được trên CPU Linux với mô hình thật và sáu đoạn mẫu.

| Truy vấn | Số đoạn khớp nguyên cụm | Hạng 1 | Hạng 2 |
|---|---:|---|---|
| Làm sao để nhóm rút kinh nghiệm sau mỗi đợt làm việc? | 0 | Sprint Retrospective (0,8477) | Lịch họp (0,8365) |
| Cách lấy chữ từ ảnh chụp trang sách | 0 | SQLite (0,8128) | OCR (0,8049) |

Câu thứ hai cho thấy cần đọc cả đoạn trích khi chọn tài liệu. Điểm 0,8128 không có nghĩa là xác suất đúng 81,28%. Chương trình luôn trả ba đoạn gần nhất, kể cả khi không có đáp án phù hợp. Hai ví dụ này chưa đủ để chọn ngưỡng trả lời cho RAG. Thời gian hiển thị gồm mã hóa và xếp hạng, loại trừ tải và khởi tạo mô hình.

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

Bảy bài kiểm thử bổ sung dùng dữ liệu giả lập cho tiền tố và Unicode, văn bản rỗng, chế độ tải, xử lý phần đệm, giới hạn token, thứ tự theo lô và thứ hạng. Không cần mạng để chạy các bài này. Hai lần chạy minh họa ở trên dùng trọng số E5 thật.

## Việc tiếp theo

Sprint 8 có thể lưu vector kèm mã tài liệu, vị trí đoạn và phiên bản mô hình để sử dụng lại, cập nhật các đoạn đã đổi và loại bỏ đoạn của tệp đã xóa.

Tham khảo [hướng dẫn của nhóm phát hành multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small).
