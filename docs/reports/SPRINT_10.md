# Sprint 10 · Chạy Qwen trong SmartFile

## Phạm vi

Sprint này thêm dịch vụ Python `LocalLLM` và nhóm lệnh `llm` cho bản v0.4.0 đang phát triển. E5 vẫn xếp hạng các đoạn tài liệu bằng lệnh `semantic`. Qwen chỉ nhận câu hỏi, chỉ dẫn hệ thống và lịch sử ngắn trong phiên chat. Chưa có thao tác đọc tệp theo mã, tóm tắt tự động hoặc hỏi đáp có dẫn nguồn.

## Cách thử trên Windows

Từ thư mục dự án, dùng môi trường ảo Python của Notebook 01. Thử kiểm tra cache trước.

```powershell
python scripts/smartfile_cli.py llm --help
python scripts/smartfile_cli.py llm status
```

Lệnh status kiểm tra tệp trong `models/models--Qwen--Qwen2.5-0.5B-Instruct/snapshots/`. Lệnh này không nạp trọng số và chưa kiểm tra khả năng sinh văn bản. Nếu báo thiếu, chạy `python scripts/smartfile_cli.py llm download` để tải từ Hugging Face. Bộ tệp chiếm khoảng 1 GB và không nằm trong gói mã nguồn. Giữ nguyên PyTorch CUDA nếu đã chạy được Notebook 01.

```powershell
python scripts/smartfile_cli.py llm ask "Dự án tên là SmartFile. Tên dự án là gì?" --stats
python scripts/smartfile_cli.py llm chat --stats
```

Trong phiên chat, nhập từng dòng rồi nhấn Enter.

```text
Dự án tên là SmartFile. Tên dự án là gì?
Tên dự án là gì?
/clear
Tên dự án là gì?
/exit
```

Mỗi lệnh ask nạp mô hình riêng. Chat chỉ nạp một lần, giữ tối đa ba cặp hỏi đáp gần nhất trong RAM. Lệnh /clear bỏ lịch sử khỏi lượt kế tiếp. Lệnh /exit kết thúc phiên. SmartFile không ghi câu hỏi hoặc câu trả lời vào SQLite hay tệp nhật ký. Văn bản đã in vẫn còn trong cửa sổ terminal. Nội dung nhập trực tiếp vào lệnh ask có thể nằm trong lịch sử PowerShell.

## Thiết bị và giới hạn

- `--device auto` chọn CUDA với float16 khi PyTorch nhận diện được CUDA, nếu không sẽ chọn CPU với float32. Có thể yêu cầu `--device cuda` hoặc `--device cpu`. Nếu thiếu VRAM, đóng kernel còn giữ mô hình khác hoặc thử lệnh bên dưới.
- `--max-new-tokens` mặc định 128, nhận giá trị 1–512. Nếu câu trả lời bị cắt, tăng giới hạn. Phần đầu vào của ứng dụng giới hạn 2.048 token tính cả mẫu hội thoại. Lần lượt bỏ những cặp hỏi đáp cũ nhất khi thiếu chỗ. Câu hỏi hiện tại quá dài sẽ bị từ chối thay vì cắt mất nội dung.
- `--stats` in thiết bị, kiểu dữ liệu, số lượt trước được gửi kèm, số token và thời gian sinh. Thời gian này không gồm khởi động Python, nạp mô hình hoặc chuẩn bị câu hỏi.
- `LocalLLM.ask` dùng mẫu hội thoại của Qwen và chỉ giải mã phần token mới. Mặc định tắt lấy mẫu ngẫu nhiên. Không thực thi câu lệnh do mô hình sinh ra.

```powershell
python scripts/smartfile_cli.py llm ask "Dự án tên là SmartFile. Tên dự án là gì?" --device cpu --max-new-tokens 64 --stats
```

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

Bộ kiểm thử Linux Python 3.12 đạt 105/105, gồm 11 bài mới dùng dữ liệu giả lập cho cache, tải có chủ đích, giới hạn đầu vào, lịch sử hội thoại, giải mã phần trả lời và xử lý thiếu VRAM. Chưa đo trên Windows hoặc RTX 2050.

Chạy riêng [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) từ cache ngoại tuyến với PyTorch 2.9.1 CPU và Transformers 5.27.1. Số lượt trước lần lượt là 0, 1 và 0. Qwen nêu lại SmartFile ở lượt hai. Sau /clear, mô hình tự đưa ra tên “Project XYZ” dù câu hỏi không cung cấp tên dự án. Cần kiểm tra thông tin trước khi dùng. Bài thử cho thấy giới hạn của mô hình nhỏ khi thiếu dữ kiện.
