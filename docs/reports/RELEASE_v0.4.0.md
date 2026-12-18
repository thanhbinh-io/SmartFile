# SmartFile v0.4.0 — Báo cáo kiểm thử trợ lý AI cục bộ

## Kết quả chính

Trên Windows, SmartFile đã chạy Qwen bằng CUDA, tạo bản nháp cho PDF và DOCX và gắn các nhãn do người dùng chọn. Tìm theo nhãn “Phản hồi” trả đúng hai tài liệu mẫu. Qwen cũng đưa thêm chi tiết thiếu căn cứ vào cả hai bản nháp. Vì vậy, phần tóm tắt mặc định hiển thị đoạn trích và chỉ hiện bản viết lại khi có `--rewrite`.

## Kiểm thử tự động

| Môi trường | Tổng số ca | Đạt | Bỏ qua | Thất bại hoặc lỗi |
|---|---:|---:|---:|---:|
| Windows · Python 3.12 | 128 | 127 | 1 | 0 |
| Linux · Python 3.12 | 128 | 128 | 0 | 0 |

Windows chạy trong 17,829 giây. Nhật ký rút gọn chưa cho biết tên của ca bị bỏ qua. Dùng tùy chọn `-v` để xem chi tiết từng ca. Trong 128 ca có 94 ca từ các Sprint trước, 11 ca cho dịch vụ Qwen, 10 ca cho tóm tắt và 13 ca cho phân loại. Kiểm thử tự động dùng mô hình giả lập ở các bước sinh văn bản. Các quan sát dưới đây đến từ những lần chạy riêng với mô hình thật.

## Sprint 10 · Hội thoại

Môi trường Windows dùng RTX 2050 với 4 GB VRAM, PyTorch 2.9.1 + CUDA 12.6, Transformers 5.27.1 và Qwen2.5-0.5B-Instruct. SmartFile tìm thấy mô hình trong bộ nhớ đệm của Notebook 01. Nhật ký chat ghi nhận CUDA và float16.

| Lượt | Token vào | Token sinh | Thời gian sinh |
|---|---:|---:|---:|
| Chào hỏi | 57 | 16 | 1,178 giây |
| Nêu tên dự án và hỏi lại trong cùng câu | 101 | 11 | 0,584 giây |

Lượt thứ hai có sẵn tên dự án trong câu hỏi. Kết quả này chưa chứng minh khả năng nhớ tên từ lượt trước. Trong lần thử riêng trên Linux, số lượt cũ gửi kèm lần lượt là 0, 1 và 0 sau khi dùng `/clear`. Mô hình vẫn có thể tự đoán tên khi thiếu dữ kiện.

## Sprint 11 · Tóm tắt và đối chiếu

| Tài liệu | Thời gian sinh bản nháp trên CUDA | Chi tiết cần kiểm tra |
|---|---:|---|
| BaoCao.pdf | 1,974 giây | Bản nháp gọi đây là nhóm nghiên cứu và xác định người phản hồi là thành viên nhóm. Bản gốc không nêu hai chi tiết này. |
| BienBan.docx | 2,120 giây | Bản nháp thêm bước xây dựng phương án tìm kiếm mới và đánh giá kết quả. Biên bản chỉ ghi kế hoạch cải tiến tìm kiếm và giao nhóm kiểm thử tổng hợp phản hồi. |

Cả hai lần chạy đều có một lượt sinh. Thời gian sinh trung bình là 2,047 giây trên hai tệp mẫu. Các số đo này không bao gồm thời gian mở ứng dụng, đọc tài liệu và nạp trọng số. Với tài liệu dài, mô hình có thể phải xử lý nhiều lượt.

## Sprint 12 · Phân loại và xác nhận nhãn

| Tài liệu | Loại đề xuất | Nhãn đã có | Nhãn được thêm | Thời gian sinh từ khóa |
|---|---|---|---|---:|
| BaoCao.pdf | Báo cáo | FPT, Thực tập, Tuần 3 | Báo cáo, Quản lý tài liệu, Kiểm thử, Phản hồi | 1,473 giây |
| BienBan.docx | Biên bản | FPT, Họp nhóm, Thực tập | Biên bản, Phản hồi, Tìm kiếm | 0,913 giây |

Sau khi lưu, PDF có 7 nhãn và DOCX có 6 nhãn. Hai tệp dùng chung FPT, Thực tập và Phản hồi. Tổng cộng có 10 nhãn phân biệt, 13 liên kết tệp–nhãn và 0 đường dẫn thiếu. Lệnh `tag find "Phản hồi"` trả lại cả hai tệp.

Thời gian sinh từ khóa trung bình là 1,193 giây. Loại tài liệu dựa trên các dấu hiệu trong văn bản kết hợp từ khóa Qwen. Hai tệp có tiêu đề rõ ràng nên chưa thể suy ra độ chính xác trên kho tài liệu khác. Một từ xuất hiện trong văn bản chưa có nghĩa là từ đó phù hợp làm nhãn.

## Kiểm tra lại

Từ thư mục gốc dự án với môi trường Python đã kích hoạt, dùng PowerShell. Các lệnh dưới đây đọc phạm vi hiện tại và không gắn thêm nhãn. Nếu cần chuyển sang thư mục mẫu, dừng watch rồi chạy `python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4` trước khi tìm.

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py" -v
python scripts/smartfile_cli.py llm status
python scripts/smartfile_cli.py search "phản hồi"
$fileId = Read-Host "Nhập mã tệp vừa tìm thấy"
python scripts/smartfile_cli.py summarize $fileId --rewrite --stats
python scripts/smartfile_cli.py classify $fileId --stats
python scripts/smartfile_cli.py tag show $fileId
python scripts/smartfile_cli.py tag list
python scripts/smartfile_cli.py tag find "Phản hồi"
```

Để thử luồng xác nhận, dùng `classify` với `--apply` trên tệp còn nhãn đề xuất. Chọn số theo danh sách hiện tại và nhấn Enter ở bước xác nhận để hủy. Kiểm tra lại bằng `tag show`. Nếu muốn lưu, chạy lại, kiểm tra tên nhãn và nhập `y`. Không dùng cố định số thứ tự từ lần chạy trước.

## Phạm vi

Chat chưa tra cứu tài liệu để trả lời có dẫn nguồn. Khi cần tìm bằng chứng, dùng `search` hoặc `semantic`, đọc đoạn trích và mở bản gốc. Tài liệu PDF chỉ chứa ảnh cần OCR trước khi có thể phân tích nội dung.

[Hướng dẫn](../../README.md) · [Sprint 10](SPRINT_10.md) · [Sprint 11](SPRINT_11.md) · [Sprint 12](SPRINT_12.md)
