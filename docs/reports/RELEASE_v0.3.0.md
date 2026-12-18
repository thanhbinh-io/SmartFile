# SmartFile v0.3.0 — Báo cáo kiểm thử tìm kiếm tài liệu

## Kết quả chính

Với hai tài liệu mẫu, tìm kết hợp đưa đoạn có thông tin về buổi trình diễn lên đầu. Chỉ dùng cosine đưa biên bản họp lên đầu. Đây là kết quả của một truy vấn cụ thể trên hai tài liệu, chưa đủ để kết luận chế độ nào tốt hơn trên cả kho cá nhân.

## Đối chiếu trên Windows

Câu hỏi thử nghiệm là “Nhóm đã tiếp nhận ý kiến sau buổi trình diễn như thế nào?”. Câu dùng để đối chiếu trong BaoCao.pdf là “Nhóm ghi nhận phản hồi sau buổi trình diễn.”

| Tệp | Cosine | Khớp từ | Điểm kết hợp | Hạng theo nghĩa | Hạng kết hợp |
|---|---:|---:|---:|---:|---:|
| BaoCao.pdf | 0,8155 | 0,4615 | 0,7447 | 2 | 1 |
| BienBan.docx | 0,8415 | 0,0769 | 0,6886 | 1 | 2 |

Điểm kết hợp dùng 80% cosine và 20% tỷ lệ từ khác nhau của truy vấn xuất hiện trong tên tệp hoặc đoạn văn. Các trọng số là lựa chọn ban đầu. Truy vấn ngắn hơn “ý kiến sau buổi trình diễn” với bộ lọc PDF và nhãn FPT trả về riêng BaoCao.pdf, điểm kết hợp 0,7860.

## Lưu và sử dụng lại vector

| Tình huống | Môi trường | Tính mới | Dùng lại |
|---|---|---:|---:|
| Lần đầu trên hai tệp mẫu | Windows | 2 | 0 |
| Chạy lại khi nội dung giữ nguyên | Windows | 0 | 2 |
| Chỉ đổi đoạn cuối của tệp Markdown 14 đoạn | Linux CPU | 1 | 13 |

Mỗi vector E5 có 384 chiều. Mỗi phần tối đa 256 token tính cả tiền tố và token đặc biệt. Các phần trong một đoạn dài có thể chồng nhau tối đa 100 ký tự. Nạp mô hình khi tìm là để mã hóa truy vấn mới. Tài liệu đã có vector hợp lệ được dùng lại.

## Kiểm thử tự động

| Môi trường | Tổng | Đạt | Bỏ qua | Thất bại hoặc lỗi |
|---|---:|---:|---:|---:|
| Windows, Python 3.12 | 94 | 93 | 1 | 0 |
| Linux, Python 3.12 | 94 | 94 | 0 | 0 |

Lần chạy Windows mất 19,249 giây. Nhật ký rút gọn không ghi rõ tên ca bỏ qua. Các bài kiểm thử tự động của Sprint 7–9 dùng dữ liệu giả lập để kiểm tra xử lý vector. Các ví dụ tìm kiếm được chạy riêng với mô hình E5 thật. Nhật ký Windows không xác nhận thiết bị dùng khi truy vấn.

## Tái hiện bằng PowerShell

Dùng môi trường đã cài thư viện và tải E5 theo [README](../../README.md). Nếu đang chạy watch thì dừng trước khi đổi phạm vi. Lệnh scan dưới đây chọn thư mục mẫu và lệnh tag add ghi nhãn FPT cho PDF.

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py" -v
python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4
python scripts/smartfile_cli.py vector build
python scripts/smartfile_cli.py vector build
python scripts/smartfile_cli.py vector status
$q = "Nhóm đã tiếp nhận ý kiến sau buổi trình diễn như thế nào?"
python scripts/smartfile_cli.py semantic $q
python scripts/smartfile_cli.py semantic $q --hybrid
$pdfId = Read-Host "Mã của BaoCao.pdf trong kết quả"
python scripts/smartfile_cli.py tag add $pdfId FPT
python scripts/smartfile_cli.py semantic "ý kiến sau buổi trình diễn" --hybrid --ext pdf --tag FPT
```

Nếu đã có vector, lần build đầu cũng có thể dùng lại cả hai. Kết quả số có thể thay đổi nhẹ theo môi trường.

## Giới hạn

- Kho hiện duyệt tuần tự các vector trong phạm vi đang chọn. Chưa có số đo độ trễ cho kho tài liệu lớn.
- Chạy lại vector build sau khi scan hoặc watch cập nhật nội dung. Tài liệu có vector cũ bị loại khỏi kết quả trong lúc chờ.
- Chưa có OCR, sinh câu trả lời hoặc đánh giá độ chính xác trên tập câu hỏi độc lập. Người dùng cần đọc trích đoạn và kiểm tra bản gốc.

[Embedding](SPRINT_07.md) · [Kho vector](SPRINT_08.md) · [Tìm theo nghĩa](SPRINT_09.md)
