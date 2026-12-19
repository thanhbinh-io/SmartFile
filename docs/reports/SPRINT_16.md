# Sprint 16 · Thư viện desktop

## Khởi động

Từ thư mục gốc với môi trường Python của SmartFile v0.5.0, chạy lệnh sau.

```powershell
python scripts/smartfile_gui.py
```

Giao diện Tkinter dùng chung thư mục đang được CLI chọn trong SQLite. Nếu chưa có chỉ mục, chạy `python scripts/smartfile_cli.py scan .\tests\fixtures\sprint4` để chọn bộ mẫu rồi nhấn F5. Khi đã có chỉ mục cá nhân, chỉ chạy scan nếu muốn đổi hoặc cập nhật phạm vi. F5 đọc lại chỉ mục và giữ bộ lọc. Lệnh này không quét lại ổ đĩa.

## Thao tác

- Ctrl+F đưa con trỏ vào ô tìm kiếm. Tìm tên, đường dẫn hoặc cụm từ trong nội dung. Enter tìm ngay, Esc xóa từ khóa và bộ lọc.
- Chọn PDF, Word (.docx), Markdown (.md) hoặc Văn bản (.txt). Có thể sắp xếp theo độ liên quan, tên, thời điểm sửa hoặc dung lượng. Giao diện hiện tối đa 200 kết quả đầu.
- Chọn một dòng để đọc đường dẫn hoặc đoạn trích. Nhấn Enter trên danh sách hoặc nhấp đúp để mở. Với loại tệp không được hỗ trợ, SmartFile mở thư mục chứa tệp.

## Kiến trúc

Điểm vào scripts/smartfile_gui.py khởi động giao diện ở src/smartfile/gui/app.py. Mô-đun library.py gọi service.find và kiểm tra lại đường dẫn trước khi gọi opener.open_document. Việc tìm kiếm chạy trên luồng riêng. Giao diện chỉ nhận kết quả của yêu cầu mới nhất và cập nhật widget trên luồng chính.

Bản này chỉ đọc chỉ mục, không tự đổi thư mục, sửa tệp, gắn nhãn hay chạy mô hình AI. Tìm theo nghĩa và RAG vẫn dùng qua CLI. Nếu cài Python Windows thiếu Tkinter, chọn Modify trong trình cài Python 3.12 và bật Tcl/Tk and IDLE.

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint16.py" -v
```

Tám ca mới đều đạt. Bộ đầy đủ trên Linux chạy 174 ca, 163 đạt, 11 bỏ qua vì thiếu PyTorch hoặc thư viện Hugging Face. Khi thử cửa sổ Tk với hai tài liệu mẫu, từ khóa “phản hồi” tìm được cả hai tệp, lọc PDF còn BaoCao.pdf. Đã thử trạng thái rỗng, đặt lại bộ lọc và thiếu chỉ mục. Thao tác gọi chương trình mở tệp trên Windows được giả lập, cần kiểm tra trực tiếp trên Windows.
