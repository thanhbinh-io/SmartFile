# Sprint 9 · Tìm theo nghĩa và kết hợp từ khóa

## Chạy trên chỉ mục Sprint 8

Mở PowerShell tại thư mục SmartFile, dùng môi trường Python đã chạy Sprint 8. Kiểm tra lệnh mới và thư mục đang chọn.

```powershell
python scripts/smartfile_cli.py semantic --help
python scripts/smartfile_cli.py vector status
```

Khi thư mục hiện tại là bộ mẫu Sprint 4, có 2 đoạn đã lưu và 0 tệp cần cập nhật, chạy luôn hai lệnh sau.

```powershell
python scripts/smartfile_cli.py semantic "Nhóm đã tiếp nhận ý kiến sau buổi trình diễn như thế nào?"
python scripts/smartfile_cli.py semantic "Nhóm đã tiếp nhận ý kiến sau buổi trình diễn như thế nào?" --hybrid --top-k 1
```

Nếu cần tạo lại chỉ mục mẫu, dừng watch trước khi đổi thư mục. Chạy lần lượt `python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4` và `python scripts/smartfile_cli.py vector build`. Lệnh scan sẽ chuyển phạm vi hiện tại sang thư mục vừa chọn.

## Đọc kết quả

Mỗi tệp xuất hiện một lần với mã dùng được cho lệnh open, đường dẫn, số thứ tự đoạn, điểm và trích đoạn. Chương trình tìm nguồn để người dùng đọc. Chưa có bước sinh câu trả lời bằng LLM.

| Tham số | Tác dụng |
|---|---|
| --top-k 3 hoặc --limit 3 | Tối đa 3 tệp khác nhau, mặc định 5 |
| --hybrid | Kết hợp cosine và độ khớp từ khóa |
| --min-score 0.8 | Giữ điểm xếp hạng từ 0,8 trở lên, mặc định không áp ngưỡng |
| --ext pdf --ext docx | Giữ một trong hai loại |
| --tag FPT --tag "Tuần 3" | Yêu cầu đủ hai nhãn |
| --device cpu | Ép chạy trên CPU. Chế độ auto ưu tiên CUDA khi dùng được |

Ví dụ khi tệp PDF có nhãn FPT.

```powershell
python scripts/smartfile_cli.py semantic "ý kiến sau buổi trình diễn" --hybrid --ext pdf --tag FPT
```

## Cách xếp hạng và giới hạn

- Mã hóa một lần cho câu hỏi bằng E5 đã lưu trên máy. Duyệt các đoạn có vector hiện hành trong SQLite. Các tệp vừa được scan hoặc watch ghi nhận có nội dung thay đổi sẽ vắng mặt cho đến khi chạy lại vector build. Nếu chưa bật watch, quét lại sau khi sửa tệp.
- Mặc định dùng độ tương đồng cosine. Điểm cao hơn xếp trước. Không có ngưỡng tự động nên tài liệu ít liên quan vẫn có thể xuất hiện.
- Với --hybrid, lấy 80% điểm cosine cộng 20% tỷ lệ các từ khác nhau của truy vấn có mặt trong tên tệp hoặc đoạn văn. Tách theo khoảng trắng và dấu câu, chuẩn hóa Unicode, giữ dấu tiếng Việt và bỏ phân biệt hoa thường. Nếu truy vấn chỉ có dấu câu thì dùng cosine. Trọng số này là lựa chọn ban đầu, chưa tối ưu trên tập lớn.
- Cả hai chế độ chỉ xét tệp có vector. Dùng search nếu cần tìm tên tệp chưa có nội dung đọc được. Duyệt tuần tự phù hợp với bộ mẫu nhỏ. Thời gian tìm tăng theo số đoạn đã lưu.
- Bộ lọc tệp và nhãn áp dụng trước khi chọn Top-K. Ưu tiên đoạn có điểm cao nhất trong mỗi tệp, sau đó xếp hạng các tệp. Điểm xếp hạng không biểu thị xác suất đúng.

## Kiểm tra

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

94 bài đạt trên Linux, gồm 10 bài mới dùng SQLite tạm và vector giả lập. Thử riêng với E5 thật trên CPU ở chế độ ngoại tuyến, dùng lại hai vector PDF và DOCX từ Sprint 8.

| Chế độ với câu hỏi mẫu | Hạng đầu | Điểm |
|---|---|---|
| Cosine | BienBan.docx | 0,8415 |
| Kết hợp | BaoCao.pdf | 0,7447 |

BaoCao.pdf có câu “Nhóm ghi nhận phản hồi sau buổi trình diễn.” Chế độ kết hợp đưa đoạn chứa các từ trùng lên đầu. Hai thang điểm khác nhau, nên so sánh vị trí tài liệu cần tìm trong mỗi danh sách. Đây là một ví dụ minh họa. Chưa đo chất lượng trên bộ tài liệu cá nhân hoặc GPU Windows.
