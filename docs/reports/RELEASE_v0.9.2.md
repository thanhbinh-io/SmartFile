# SmartFile v0.9.2 — Danh sách kiểm tra QA vòng 3

Bản thử nghiệm sau QA vòng 2. Dùng bản sao dự án và thư viện mẫu biệt lập với LOCALAPPDATA, TEMP và cache riêng. Dừng tất cả các watcher cũ trước khi đổi bản. Công cụ cập nhật chỉ sao lưu tệp dự án bị sửa. Hãy sao lưu riêng trạng thái ứng dụng nếu cần phục hồi chỉ mục và nhãn.

## Ưu tiên trên Windows

1. Cho watcher A lỗi ngay lần khởi động đầu tiên rồi chọn B trong thời gian chờ. B vẫn phải được giữ. Nếu không có lần chọn mới, watcher có thể thử lại. Phép kiểm tra trong giao dịch ghi dùng bảng selection_epoch. Lượt quét chủ động mới, kể cả quét lại thư viện đã chọn, có thể khiến watcher đang khởi động dừng để tránh ghi sai phạm vi.
2. R2-F1. Gắn nhãn cho AbC.txt, xóa bản mẫu và quét lại. Tạo abc.txt mới, quét rồi gắn nhãn khác. Đổi thành AbC.txt ngoài ứng dụng và thêm added.md. Thử riêng scan và watch. Phải tìm được added.md. ID, sao và nhãn mới được giữ. Nhãn cũ ở đích xuất hiện qua tag missing dưới khóa /@missing/ duy nhất. Xác nhận rebind trên một tệp thử. Không tự nối nhãn theo tên. Chỉ áp dụng khi xác minh được đúng tệp đổi hoa/thường.
3. R2-F2. Chọn thư mục Học tập đã lưu là học tập. Kiểm tra mô tả trước và sau khi cập nhật bản nháp, lưu và mở lại.
4. R2-F3. Kiểm tra câu có 3 buổi trong tuần 3, mười lăm buổi, hai mươi mốt buổi, 5 bản tài liệu, sai đơn vị, hai câu khớp mâu thuẫn và câu chỉ nêu địa điểm. Tách chế độ trích trực tiếp, mô hình và từ chối. Quy tắc chỉ hỗ trợ một số cấu trúc tiếng Việt. Không dùng kết quả mẫu để suy ra độ chính xác chung.
5. Chạy toàn bộ unit test, 57 ca vòng 1 chưa chạy độc lập, các ca từng trượt và 8 luồng E2E. Kiểm tra cả stderr khi đóng. Ghi đúng ca chưa chạy và ca bị chặn quyền liên kết.
6. Chạy rag evaluate lần lượt CPU rồi CUDA với tên CSV mới trong vùng tạm. So sánh đáp án và nguồn từng câu. Thử Caps Lock thật, giao diện 930×590 ở 125% và 150%, VRAM sau nhiều lần chuyển thiết bị. Chưa chứng nhận bộ cài EXE.

## Giới hạn

Các bài mới dùng SQLite tạm, mô phỏng lỗi Observer và hộp chọn thư mục, đưa bản nháp giả vào bộ kiểm tra RAG. Chúng không chứng minh chất lượng Qwen thực hoặc hành vi của Windows. Kết quả kiểm thử máy đích cần ghi riêng.
