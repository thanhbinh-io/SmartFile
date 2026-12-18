# Sprint 13 · Chọn ngữ cảnh có nguồn cho RAG

## Mục tiêu

Xem những đoạn tài liệu SmartFile sẽ đưa vào câu hỏi cho Qwen. Bước này dùng E5 để truy hồi, sau đó dùng tokenizer Qwen để đếm toàn bộ đầu vào. Chưa nạp trọng số Qwen để viết câu trả lời. Giai đoạn hỏi đáp thuộc Sprint 14.

## Chạy thử

Trong PowerShell, mở thư mục gốc dự án và dùng môi trường Python của v0.4.0.

```powershell
python scripts/smartfile_cli.py rag context --help
python scripts/smartfile_cli.py vector status
```

Nếu thư mục hiện tại đã có hai đoạn hợp lệ của bộ mẫu Sprint 4, có thể tìm ngay. Khi cần đổi phạm vi, dừng watch trước rồi dùng `python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4`. Chạy `python scripts/smartfile_cli.py vector build` khi cần tạo hoặc cập nhật vector. Để kiểm tra cache Qwen, chạy `python scripts/smartfile_cli.py llm status`.

```powershell
$q = "Trong báo cáo thực tập tuần 3, nhóm đã thực hiện những công việc gì?"
python scripts/smartfile_cli.py rag context $q
python scripts/smartfile_cli.py rag context $q --tag "Tuần 3" --ext pdf --show-prompt
python scripts/smartfile_cli.py rag context "Ai chịu trách nhiệm tổng hợp phản hồi?" --tag "Họp nhóm" --ext docx
```

Hai ví dụ dùng nhãn yêu cầu bộ mẫu đã được gắn nhãn tương ứng. Bỏ bộ lọc nhãn nếu máy chưa có các liên kết này. Mã tệp có thể khác giữa các máy.

## Đọc kết quả

- Mã [S1], [S2] chỉ có ý nghĩa trong một lần truy hồi. Mỗi mã ánh xạ đến một đường dẫn, mã tệp và số thứ tự đoạn trong kho vector. Số đoạn khác số trang. Muốn mở tài liệu trên Windows, thay ID trong `python scripts/smartfile_cli.py open ID` bằng mã tệp thực tế.
- Lệnh semantic cũ vẫn chọn một đoạn tốt nhất cho mỗi tệp. Lệnh rag context có thể lấy nhiều đoạn trong một tệp. Những đoạn giống nhau sau khi chuẩn hóa Unicode và khoảng trắng chỉ được chọn một lần.
- Mặc định dùng tìm kết hợp với 80% cosine và 20% khớp từ. Dùng `--semantic-only` để chỉ xét cosine. `--min-score` là ngưỡng điểm xếp hạng. Điểm cao không đảm bảo tài liệu có đáp án.
- `--top-k` mặc định 3 đoạn tổng cộng và `--per-file` mặc định 2 đoạn mỗi tệp. Mỗi tham số cho phép 1–20. Lặp `--ext` để chọn nhiều loại tệp và lặp `--tag` để yêu cầu đủ các nhãn.
- `--budget` giới hạn số token đầu vào, tối đa 2.048 theo cấu hình SmartFile. Số token đã tính cả chỉ dẫn hệ thống, câu hỏi, mã nguồn, văn bản, định dạng JSON và mẫu hội thoại. Đoạn không vừa được bỏ qua để thử đoạn kế tiếp. Nếu không có nguồn phù hợp thì không tạo lời nhắc. Chưa tính token đầu ra ở bước này.
- `--show-prompt` in chỉ dẫn và dữ liệu chuẩn bị gửi cho Qwen. Đường dẫn cục bộ và nhãn do SmartFile quản lý chỉ xuất hiện trong phần đối chiếu trên terminal. Nội dung trích vẫn có thể chứa dữ liệu riêng tư. `--device cpu` chạy E5 trên CPU.
- SmartFile kiểm tra tệp gốc trước khi chấp nhận đoạn và bỏ qua nguồn không xác minh được. Nếu đã sửa tệp mà không bật watch, hãy scan lại trước khi chạy vector build.

## Kết quả thử với hai tệp mẫu

Chạy ngoại tuyến trên CPU Linux với E5, tokenizer Qwen thật và bộ nhãn của Sprint 12.

| Truy vấn | Kết quả | Token đầu vào |
|---|---|---:|
| Câu hỏi về báo cáo tuần 3, không lọc | [S1] BaoCao.pdf (0,7664), [S2] BienBan.docx (0,6940) | 238 |
| Người phụ trách tổng hợp phản hồi, lọc DOCX và Họp nhóm | [S1] BienBan.docx (0,8295) | 148 |

Trong ví dụ đầu, PDF ghi nhận việc thử nghiệm công cụ quản lý tài liệu và thu thập phản hồi sau buổi trình diễn. Biên bản đề cập đến nhiệm vụ của nhóm kiểm thử nhưng chưa xác nhận mốc tuần 3. Khi cần giới hạn đúng báo cáo tuần 3, dùng bộ lọc nhãn và định dạng. Chưa có đánh giá độ chính xác trên kho cá nhân lớn.

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

Bộ kiểm thử trên Linux đạt 141/141. Trong đó, 13 ca bổ sung dùng SQLite tạm, vector và tokenizer giả lập. Kiểm tra nhiều đoạn cùng tệp, lọc trùng, giới hạn token, nguồn cũ, đổi thư mục, ký tự điều khiển, lọc nhãn và hành vi của lệnh semantic cũ. Lượt thử riêng sử dụng mô hình E5 thật. Bộ đếm ngữ cảnh và hàm chuẩn bị đầu vào của LocalLLM cùng trả về 238 token cho câu hỏi đầu tiên. Chưa kiểm tra trên GPU Windows.
