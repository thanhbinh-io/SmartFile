# Sprint 18 · Trợ lý AI trên desktop

## Chạy thử

Giữ nguyên môi trường và mô hình của SmartFile. Trong PowerShell, chạy từ thư mục gốc.

```powershell
python scripts/smartfile_cli.py llm status
python scripts/smartfile_gui.py
```

Nếu thiếu mô hình, tải E5 bằng `python scripts/embedding_demo.py --download` và Qwen bằng `python scripts/smartfile_cli.py llm download`. Các nút trợ lý sử dụng bộ nhớ đệm cục bộ. Chọn tệp ở thư viện trước khi mở **Trợ lý AI**. Để đổi tệp, quay về thư viện rồi chọn lại.

| Mục | Dữ liệu và thao tác |
|---|---|
| Hỏi tài liệu | Tìm trong toàn bộ thư mục đang chọn, kể cả các tệp ngoài bộ lọc giao diện. Mỗi câu hỏi độc lập. Bấm nút [S1] hoặc mã tương ứng để mở tài liệu tham chiếu. |
| Tóm tắt | Xem các đoạn nguyên văn của tệp đang chọn. Bật tùy chọn viết thêm bản nháp nếu cần. Đối chiếu bản nháp với bản gốc. |
| Phân loại và nhãn | Xem loại tài liệu, từ khóa và bằng chứng. Tích nhãn cần gắn và xác nhận danh sách trước khi lưu. Nếu tệp hay danh sách nhãn đã thay đổi, hãy phân tích lại. |
| Chat Qwen | Chỉ dùng nội dung tự nhập và tối đa ba lượt hội thoại trước. Chọn Xóa chat hoặc đóng cửa sổ để bỏ lịch sử. |

## Kiểm tra với bộ mẫu

1. Chọn thư mục tests/fixtures/sprint4 nếu muốn dùng dữ liệu mẫu. Thao tác này đổi phạm vi chung với CLI. Quét lại khi tài liệu thay đổi và bấm Cập nhật vector.
2. Chọn BaoCao.pdf, mở trợ lý và hỏi “Ai chịu trách nhiệm tổng hợp phản hồi?”. Kiểm tra Biên bản họp nhóm trong BienBan.docx. Khi đọc trực tiếp từ bảng, dòng trạng thái cho biết không sinh bằng Qwen.
3. Hỏi “Doanh thu của dự án là bao nhiêu?” để kiểm tra phản hồi khi thiếu dữ kiện.
4. Chuyển sang Tóm tắt và Phân loại để kiểm tra tệp PDF đã chọn. Tắt chế độ chỉ dùng quy tắc để thử Qwen. Chỉ xác nhận khi thực sự muốn gắn nhãn.

## Kỹ thuật và giới hạn

Các tác vụ chạy ở luồng riêng, dùng chung khóa với tìm kiếm và lập chỉ mục. Tkinter nhận kết quả qua hàng đợi. Chờ tác vụ xong trước khi đóng trợ lý. Thanh trạng thái cho biết thời gian xử lý, gồm cả lúc nạp mô hình. Chọn cpu nếu CUDA thiếu bộ nhớ. Mỗi lượt có thể nạp lại trọng số nên sẽ có độ trễ.

Hỏi đáp sử dụng cơ chế đối chiếu nguồn của Sprint 14–15. Đoạn liên quan không đảm bảo có đáp án. Qwen 0.5B có thể thêm chi tiết ngoài tài liệu hoặc đổi ngôn ngữ. Trong thử nghiệm chat, mô hình có lần chào bằng tiếng Anh dù câu hỏi bằng tiếng Việt.

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint18.py" -v
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

198 kiểm thử đạt trên Linux, gồm 13 ca mới. Đã thử giao diện Tk với SQLite tạm, E5 và Qwen trên CPU. Xác nhận gắn một nhãn được mô phỏng trên bộ mẫu. Chưa thử mở tệp bằng ứng dụng Windows hoặc chạy GPU RTX 2050.
