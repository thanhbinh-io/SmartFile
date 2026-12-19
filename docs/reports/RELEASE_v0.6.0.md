# SmartFile v0.6.0 · Giao diện desktop và trợ lý AI

## Phạm vi

| Sprint | Thay đổi |
|---|---|
| [16](SPRINT_16.md) | Duyệt chỉ mục, xem đoạn khớp, sắp xếp và mở tệp. |
| [17](SPRINT_17.md) | Quét thư mục, quản lý nhãn, lọc nâng cao và tìm kiếm E5. |
| [18](SPRINT_18.md) | Hỏi đáp, tóm tắt, phân loại, xác nhận nhãn và chat tại máy. |

## Kết quả quan sát

Thử nghiệm trên CPU Linux dùng Tkinter, SQLite tạm, multilingual-e5-small và Qwen2.5-0.5B-Instruct. Bộ mẫu gồm BaoCao.pdf và BienBan.docx.

- Từ khóa “phản hồi” khớp hai tệp. Tìm kết hợp “ý kiến sau buổi trình diễn” xếp BaoCao.pdf đầu tiên.
- Câu hỏi “Ai chịu trách nhiệm tổng hợp phản hồi?” trả về “Nhóm kiểm thử” từ hàng phân công trong BienBan.docx. Hệ thống đọc trực tiếp bảng ở lần này.
- Với câu hỏi về doanh thu, trợ lý thông báo thiếu dữ kiện. Các câu trả lời có nguồn vẫn cần đối chiếu với tài liệu gốc.
- Đã thử trích đoạn, tạo bản nháp, phân loại và gắn một nhãn trên dữ liệu tạm. Các bước xác nhận trong kiểm thử tự động được mô phỏng.

## Kiểm tra lại trên Windows

Tại thư mục gốc, kích hoạt môi trường Python hiện có rồi chạy các lệnh sau.

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
python scripts/smartfile_gui.py
```

Bộ kiểm thử Linux đạt 198/198. Đây là số ca kiểm thử phần mềm, không đo độ chính xác trả lời của mô hình. Trên Windows, kiểm tra thêm việc mở tệp mặc định, hiển thị tiếng Việt, kích thước cửa sổ và chế độ CUDA. Chưa có kết quả xác nhận các bước này cho v0.6.0.

## Giới hạn và dữ liệu

- Gói mã nguồn cần môi trường Python, Tkinter và các thư viện trong [hướng dẫn](../../README.md). Mô hình được tải riêng. Chưa có bộ cài Windows đi kèm.
- Kết quả thư viện giới hạn 200 dòng. Bộ lọc giao diện không giới hạn phạm vi hỏi đáp. Hãy chọn đúng thư mục trước khi hỏi.
- Giao diện và CLI dùng chung dữ liệu trong `%LOCALAPPDATA%\SmartFile`. Dừng ứng dụng trước khi sao lưu chỉ mục và nhãn.
- Nạp mô hình có thể gây trễ. Khi thiếu VRAM, thử chọn CPU ở cửa sổ trợ lý. Qwen có thể đổi ngôn ngữ hoặc tạo nội dung ngoài nguồn.
