# Sprint 5 · Nhãn tài liệu trong SmartFile

## Bắt đầu với bộ mẫu Sprint 4

Chạy lệnh trong thư mục dự án với môi trường Python của Sprint 4. Dừng watch trước khi đổi thư mục. Nếu đã chọn bộ mẫu, chỉ cần tìm lại mã tệp.

```powershell
python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4
python scripts/smartfile_cli.py search "phản hồi"
```

Ví dụ dưới đây giả sử mã 19 là BaoCao.pdf và mã 20 là BienBan.docx. Thay bằng hai mã hiện ra trên máy bạn. Sau khi tạo lại chỉ mục, mã số có thể thay đổi.

```powershell
python scripts/smartfile_cli.py tag add 19 "Thực tập" "Tuần 3"
python scripts/smartfile_cli.py tag add 20 "Thực tập" "Họp nhóm"
python scripts/smartfile_cli.py tag list
python scripts/smartfile_cli.py tag find "Thực tập"
python scripts/smartfile_cli.py tag find "Thực tập" "Tuần 3"
```

Với dữ liệu mới, truy vấn đầu trả hai tệp, truy vấn sau chỉ trả PDF. Dùng lệnh open với mã kết quả để mở bản gốc.

## Tra cứu lệnh

Sau tiền tố `python scripts/smartfile_cli.py`, dùng một trong các lệnh sau.

| Lệnh | Tác dụng |
|---|---|
| `tag create "Ôn tập"` | Tạo nhãn rỗng |
| `tag add 19 "Ôn tập" "Agile"` | Gắn nhiều nhãn, tự tạo nếu thiếu. Gắn lặp không tăng số lượng |
| `tag show 19` | Hiện đường dẫn và các nhãn đang gắn |
| `tag list` | Đếm tệp đang có và đường dẫn thiếu của từng nhãn |
| `tag find "Ôn tập" "Agile"` | Tìm những tệp có đủ cả hai nhãn |
| `tag remove 19 "Agile"` | Gỡ riêng nhãn khỏi một tệp, vẫn giữ tên nhãn |
| `tag rename "Ôn tập" "Ôn thi"` | Đổi tên cho toàn bộ tệp thuộc gốc đang chọn |
| `tag delete "Ôn thi"` | Xem số liên kết sẽ bị xóa. Lệnh yêu cầu thêm --yes để xác nhận |
| `tag missing` | Liệt kê các đường dẫn tương đối đã có nhãn nhưng không còn trong chỉ mục |
| `tag rebind "Cu/BaoCao.pdf" 25` | Chuyển toàn bộ nhãn từ đường dẫn cũ đang thiếu vào mã mới, giữ nhãn sẵn có ở đích |

Tên nhãn được chuẩn hóa Unicode NFC, loại khoảng trắng dư, không phân biệt hoa thường và có phân biệt dấu tiếng Việt. Đổi tên trùng một nhãn khác bị từ chối để tránh gộp nhầm.

## Quan hệ nhiều – nhiều và dữ liệu cục bộ

Mỗi tệp có nhiều nhãn và mỗi nhãn có thể gắn với nhiều tệp. Ví dụ hai tệp khác nhau cùng mang nhãn Thực tập nhưng chỉ báo cáo mang nhãn Tuần 3.

| Cơ sở dữ liệu | Bảng | Vai trò |
|---|---|---|
| index.sqlite3 | roots, files | Xác định thư mục đang chọn và chuyển mã tệp sang đường dẫn |
| tags.sqlite3 | tags | Lưu tên hiển thị và khóa so sánh duy nhất trong từng thư mục gốc |
| tags.sqlite3 | file_tags | Mỗi dòng là một cặp mã nhãn và đường dẫn tương đối. Cặp này không trùng lặp |

Các bảng nhãn được tạo khi chạy lệnh tag lần đầu sau khi quét. Trong phiên làm việc, SQLite gắn cơ sở dữ liệu nhãn vào kết nối của chỉ mục để truy vấn cả hai trong cùng giao dịch. Khóa ngoại file_tags.tag_id trỏ tới tags.id. Lệnh xóa nhãn có xác nhận chỉ xóa nhãn và các liên kết tương ứng.

- Vị trí trên Windows là `%LOCALAPPDATA%\SmartFile\tags.sqlite3`. Sao lưu tệp này khi đã dừng SmartFile. Không đưa hai tệp SQLite lên Git.
- Nhãn thuộc một thư mục gốc và một đường dẫn tương đối. Cùng một tài liệu được quét từ hai gốc khác nhau có hai phạm vi nhãn riêng.
- Tạo lại index.sqlite3 rồi quét đúng gốc và đường dẫn cũ sẽ khôi phục liên kết dù mã tệp đổi. Mất tags.sqlite3 sẽ mất nhãn thủ công.
- Khi đổi tên hoặc chuyển tệp, chạy scan hoặc chờ watch đồng bộ, dùng tag missing và search xác minh đích, rồi dùng tag rebind. Nếu thay tài liệu khác vào đúng đường dẫn cũ trước khi chuyển nhãn, tài liệu mới sẽ nhận nhãn của đường dẫn đó.

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py" -v
```

Có 12 ca mới kiểm tra nhãn Unicode, nhiều nhãn, gỡ và xóa, đổi tên, bảo toàn giao dịch, cách ly thư mục, tạo lại chỉ mục, theo dõi thay đổi, chuyển nhãn và gọi CLI qua các tiến trình riêng. Các ca dùng thư mục tạm và không sửa dữ liệu thật.
