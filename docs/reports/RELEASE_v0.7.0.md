# SmartFile v0.7.0 — Sắp xếp tài liệu cá nhân

| Phạm vi | Hành vi |
|---|---|
| [Sprint 19](SPRINT_19.md) | Lưu cấu trúc và mô tả theo thư viện. Xem trước các thư mục cần tạo. |
| [Sprint 20](SPRINT_20.md) | Gợi ý tên và xếp hạng tối đa ba vị trí bằng nội dung, mô tả và tên thư mục. |
| [Sprint 21](SPRINT_21.md) | Duyệt đường dẫn, chuyển tệp và nhãn, ghi lịch sử và hoàn tác theo thứ tự mới nhất trước. |

## Kết quả đã ghi nhận

Trong thử nghiệm Sprint 20 trên CPU Linux với Qwen và E5, bản sao BaoCao.pdf được xếp vào Thực tập/Báo cáo tuần và BienBan.docx vào Thực tập/Biên bản họp ở vị trí đầu tiên. Hai ví dụ chỉ minh họa cách dùng.

Ở Sprint 21, bộ kiểm thử Linux có 238 ca, 227 đạt và 11 bỏ qua vì thiếu PyTorch hoặc thư viện Hugging Face. Cả 12 ca mới đều đạt. Luồng giao diện dùng chế độ quy tắc và phản hồi xác nhận mô phỏng. Sau khi hoàn tác, bản sao PDF trở về vị trí cũ và giữ nhãn FPT.

## Kiểm tra trên Windows trước khi phát hành

Chưa có kết quả kiểm thử Windows được ghi nhận cho bản này. Chạy từ thư mục dự án với môi trường ảo đã kích hoạt.

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
python scripts/smartfile_gui.py
```

1. Dùng thư viện tạm với hai bản sao PDF và DOCX. Lưu cấu trúc, tạo thư mục và kiểm tra lại sau khi mở ứng dụng.
2. Gắn nhãn, xem đề xuất, thử hủy và kiểm tra tệp vẫn ở vị trí cũ.
3. Xác nhận chuyển, tìm theo tên mới và kiểm tra nhãn. Thử trùng tên trên bản sao và xác minh cả hai tệp còn nguyên.
4. Hoàn tác và kiểm tra tên, đường dẫn, nhãn cùng nội dung gốc.

## Giới hạn và khôi phục

Tránh sửa tệp đồng thời bằng chương trình khác. Di chuyển và ghi SQLite là hai thao tác riêng. Nếu ứng dụng dừng đột ngột, kiểm tra cả hai đường dẫn, quét lại và đối chiếu nhãn. Lịch sử nằm trong index.sqlite3 và sẽ mất nếu xóa cơ sở dữ liệu này. Dừng ứng dụng trước khi sao lưu index.sqlite3, tags.sqlite3 và folders.sqlite3 trong `%LOCALAPPDATA%\SmartFile`. Sao lưu tài liệu gốc riêng.
