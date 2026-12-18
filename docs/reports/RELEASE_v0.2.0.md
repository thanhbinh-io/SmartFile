# SmartFile v0.2.0 — Báo cáo kiểm thử

## Tình huống đối chiếu trên Windows

Dùng BaoCao.pdf và BienBan.docx trong tests/fixtures/sprint4. Cả hai cùng nhãn FPT và Thực tập. PDF có thêm Tuần 3, DOCX có thêm Họp nhóm.

| Thao tác | Kết quả quan sát |
|---|---|
| Tìm “phản hồi” | Hai tệp, có đoạn trích từ trang thứ hai của PDF và bảng Word |
| Lọc DOCX | BienBan.docx |
| Lọc FPT và Tuần 3 | BaoCao.pdf |
| Lọc 1 KB đến 1 MB | BaoCao.pdf (24 806 byte) và BienBan.docx (36 901 byte) |
| Tìm “phản hồi” với PDF, FPT, tối thiểu 1 KB, giới hạn 5 | BaoCao.pdf |

## Kiểm thử tự động

| Nhóm | Số ca đạt trên Linux |
|---|---:|
| Sprint 1 · Quét và mở tệp | 15 |
| Sprint 2 · Tìm trong nội dung | 9 |
| Sprint 3 · Đồng bộ theo sự kiện | 10 |
| Sprint 4 · Đọc PDF và DOCX | 10 |
| Sprint 5 · Quản lý nhãn | 12 |
| Sprint 6 · Lọc và sắp xếp | 11 |
| **Tổng** | **67** |

Bộ mã Sprint 6 trên Linux Python 3.12 đã chạy đủ 67 ca. Trên Windows, kết quả cuối là `OK (skipped=1)`. Đoạn kết quả Windows chưa xác định tên ca bỏ qua. Các số liệu này thuộc giai đoạn chuẩn bị phiên bản.

Để kiểm tra lại trên Windows từ thư mục gốc dự án, chạy trong PowerShell.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests/unit -p "test_sprint*.py" -v
```

## Giới hạn và dữ liệu cần giữ

- Tìm kiếm dựa vào chuỗi ký tự, có phân biệt dấu tiếng Việt. PDF chỉ có ảnh cần OCR. Bản này chưa trích xuất văn bản trong ảnh hoặc tệp .doc cũ.
- Nhãn phụ thuộc thư mục gốc và đường dẫn tương đối. Sau khi di chuyển tệp, đối chiếu bằng `tag missing` và dùng `tag rebind` để chuyển nhãn.
- SQLite lưu nội dung và nhãn cục bộ. Sao lưu tags.sqlite3 trước khi thay đổi vùng dữ liệu. Không đưa dữ liệu riêng tư vào Git.

## Tài liệu liên quan

[Đọc tài liệu](SPRINT_04.md) · [Quản lý nhãn](SPRINT_05.md) · [Tìm kiếm nâng cao](SPRINT_06.md)
