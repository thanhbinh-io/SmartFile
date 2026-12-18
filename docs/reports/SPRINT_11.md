# Sprint 11 · Tóm tắt tài liệu theo mã tệp

## Dùng thử

Dùng Python và mô hình Qwen của Sprint 10. Chạy từ thư mục gốc SmartFile sau khi đã chuyển sang nhánh dành cho Sprint 11. Lệnh tìm kiếm trả mã của tệp thuộc thư mục đang chọn.

```powershell
python scripts/smartfile_cli.py summarize --help
python scripts/smartfile_cli.py search "phản hồi"
```

Nếu muốn chọn bộ mẫu, dừng watch trước khi đổi phạm vi và chạy `python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4`. Tìm lại mã sau khi scan. Ví dụ dưới đây dùng 19 cho PDF và 20 cho DOCX. Thay bằng mã thực tế trên máy.

```powershell
python scripts/smartfile_cli.py summarize 19 --stats
python scripts/smartfile_cli.py summarize 20 --rewrite --stats
```

Nếu thiếu VRAM, thêm `--device cpu`. Nếu thiếu mô hình, kiểm tra `llm status` và dùng `llm download` khi cần. Không cần chạy vector build.

## Cách đọc kết quả

- Mặc định hiển thị tối đa hai đoạn trích từ văn bản đã đọc. Số đoạn chỉ thứ tự trong lần chia văn bản này, độc lập với số trang và số đoạn E5. Các ký tự điều khiển và xuống dòng được hiển thị thành khoảng trắng.
- Với tệp rất ngắn, hai đoạn có thể bao gồm toàn bộ nội dung. Bộ mẫu PDF và DOCX đều thuộc trường hợp này. Khi không cần chọn lọc, chương trình có thể bỏ qua bước nạp và sinh bằng Qwen.
- Với nhiều đoạn, Qwen tạo bản nháp nội bộ. Ứng dụng so khớp từ giữa bản nháp với đoạn nguồn, ưu tiên từ xuất hiện nhiều trong nhóm và hạn chế lặp lại ý đã chọn. Mỗi nhóm giữ tối đa hai đoạn theo thứ tự gốc. Tài liệu dài được xử lý qua nhiều vòng, có thể bỏ sót ý quan trọng.
- `--rewrite` hiển thị thêm bản nháp Qwen bên dưới phần trích. Nếu có nhiều vòng, bản nháp cuối dựa trên những đoạn đã chọn trong các vòng trước. Mỗi lượt sinh tối đa 96 token. Thời gian trong `--stats` chỉ tính các lượt sinh.
- Trước khi xử lý, SmartFile kiểm tra thư mục đang chọn, đường dẫn, metadata và nội dung tệp so với chỉ mục. Sau khi mô hình chạy, chương trình kiểm tra lại trước khi xuất. Khi tệp thay đổi hãy chạy scan lại. Thao tác này không ghi bản tóm tắt vào SQLite hoặc chỉnh sửa tài liệu gốc.

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

Trên Linux, 115 bài đạt, gồm 10 bài mới dùng SQLite tạm, tài liệu mẫu và mô hình giả lập. Các ca gồm giới hạn phạm vi, tệp rỗng, mất tệp, nội dung đổi nhưng metadata giữ nguyên, thay đổi trong lúc xử lý, văn bản dài và xuất ra terminal.

Chạy riêng hai tệp mẫu bằng Qwen2.5-0.5B-Instruct trên CPU ngoại tuyến. Với BaoCao.pdf, bản nháp gọi nhóm là nhóm nghiên cứu dù tài liệu không xác nhận. Với BienBan.docx, bản nháp thêm bước đánh giá kết quả. Cả hai ví dụ cho thấy cần đối chiếu với đoạn trích và bản gốc trước khi sử dụng. Chưa kiểm thử Sprint 11 trên Windows và GPU.
