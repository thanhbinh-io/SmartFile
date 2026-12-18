# Sprint 12 · Phân loại tài liệu và gợi ý nhãn

## Dùng thử trong PowerShell

Chạy từ thư mục gốc dự án với môi trường Python của Sprint 10. Dùng mã tệp hiện bên cạnh kết quả tìm kiếm. Số 19 và 20 dưới đây chỉ là ví dụ.

```powershell
python scripts/smartfile_cli.py classify --help
python scripts/smartfile_cli.py search "phản hồi"
python scripts/smartfile_cli.py classify 19 --stats
python scripts/smartfile_cli.py classify 20 --stats
```

Nếu chưa chọn bộ mẫu, dừng watch trước khi đổi phạm vi. Lệnh `python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4` chọn lại hai tệp mẫu. Tìm mã mới sau khi quét. Không cần tạo kho vector.

## Chọn nhãn

```powershell
python scripts/smartfile_cli.py classify 19 --apply
python scripts/smartfile_cli.py tag show 19
```

- Mặc định chỉ xem trước. Mỗi nhãn có đoạn văn đi kèm. Dấu “dùng lại” cho biết nhãn đã tồn tại trong thư mục nhưng chưa được gắn cho tệp này.
- Với `--apply`, xem danh sách mới nhất, nhập số như `1,3` hoặc `*` để chọn tất cả. Nhấn Enter khi chưa nhập gì để hủy. Sau khi đọc lại các tên đã chọn, nhập `y` để lưu, hoặc nhấn Enter để hủy. Tên và thứ tự có thể khác giữa những lần chạy.
- Nếu muốn gỡ một nhãn đã thêm, dùng mã tệp và tên chính xác. Ví dụ `python scripts/smartfile_cli.py tag remove 19 "Kiểm thử"`. Lệnh này chỉ gỡ liên kết với tệp đã chọn.
- Chỉ nhãn được duyệt mới ghi vào tags.sqlite3. Tên tệp và vị trí bản gốc giữ nguyên. Loại đề xuất chỉ được lưu như một nhãn nếu người dùng chọn nó.

## Cách hoạt động

1. Kiểm tra mã trong thư mục hiện tại, đối chiếu nội dung đã lập chỉ mục và tệp gốc bằng bộ đọc Sprint 11. Hỗ trợ TXT, Markdown, PDF có chữ và DOCX.
2. Qwen cục bộ gợi ý từ khóa. Với văn bản dài hơn 1.500 byte UTF-8 sau khi xử lý dấu điều khiển của mô hình, chương trình lấy mẫu phần đầu, giữa và cuối để đưa vào Qwen. Dùng `--device cpu` khi thiếu VRAM hoặc `--rules-only` để bỏ qua Qwen.
3. Chỉ giữ các cụm từ có trong văn bản sau khi chuẩn hóa Unicode, khoảng trắng và hoa thường. Kết hợp với các cụm từ theo chủ đề, mốc tuần và nhãn đã có trong phạm vi hiện tại. Loại đề xuất dựa vào dấu hiệu sớm trong 180 ký tự đầu hoặc dấu hiệu được từ khóa Qwen hỗ trợ. Nếu không có căn cứ thì hiện “Chưa xác định”.
4. Trình bày tối đa 6 nhãn chưa gắn cùng đoạn chứa cụm từ. Kiểm tra lại tệp, phạm vi và danh sách nhãn trước khi ghi. Nếu có thay đổi trong thời gian xác nhận, chạy lại classify để xem đề xuất mới.

## Kết quả kiểm tra

Đã thử với Qwen2.5-0.5B-Instruct thật trên CPU Linux, dùng cache ngoại tuyến và dữ liệu SQLite tạm. Hai tệp đều mang nhãn FPT và Thực tập.

| Tệp | Loại đề xuất | Nhãn riêng đã gắn | Gợi ý chưa gắn trước khi lưu |
|---|---|---|---|
| BaoCao.pdf | Báo cáo | Tuần 3 | Báo cáo, Quản lý tài liệu, Kiểm thử, Phản hồi, SMARTFILE |
| BienBan.docx | Biên bản | Họp nhóm | Biên bản, Kiểm thử, Phản hồi, Tìm kiếm |

Đã xác nhận lưu riêng Báo cáo và Kiểm thử vào PDF trong cơ sở dữ liệu thử nghiệm. Ba nhãn cũ vẫn còn. Các bài kiểm thử kiểm tra cả hủy, nhập sai, phòng trùng, tệp thay đổi và dữ liệu ngoài thư mục. 128/128 bài đạt trên Linux, gồm 13 bài mới với Qwen giả lập. Chưa đo trên Windows hoặc GPU.

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

## Giới hạn

Đây là bộ quy tắc kết hợp gợi ý từ khóa của Qwen. Một cụm từ có thể xuất hiện trong phần tham chiếu hoặc câu phủ định. Đoạn trích giúp người dùng kiểm tra mức độ phù hợp. Tên loại tài liệu hiện giới hạn ở báo cáo, biên bản, kế hoạch, hợp đồng, hóa đơn, hướng dẫn, bài giảng, đề thi và ghi chú. Hai tài liệu mẫu chưa đủ để đánh giá độ chính xác tổng quát.
