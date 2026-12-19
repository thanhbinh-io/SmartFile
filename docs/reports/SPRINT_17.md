# Sprint 17 · Quản lý tài liệu trên desktop

## Chạy ứng dụng

Từ thư mục dự án trên nhánh có Sprint 16, chạy `python scripts/smartfile_gui.py` với môi trường ảo của SmartFile. GUI và CLI dùng chung dữ liệu cục bộ.

1. Dừng phiên watch cũ nếu đang chạy. Chọn **Chọn thư mục** và xác nhận để quét cả thư mục con. Thao tác này thay đổi phạm vi đang chọn trong SQLite cho cả GUI và CLI.
2. **Quét lại** cập nhật chỉ mục từ đĩa. F5 chỉ tải lại kết quả từ SQLite. Bản gốc giữ nguyên vị trí.
3. Mở **Chi tiết và nhãn** để xem đường dẫn, mã tệp, dung lượng và đoạn trích nếu có. Nhập một nhãn rồi chọn **Gắn nhãn**. Để gỡ, chọn nhãn trong danh sách rồi xác nhận. Nhãn gắn với đường dẫn trong thư mục đang chọn.
4. Mở **Bộ lọc** để nhập một nhãn, khoảng dung lượng và ngày sửa theo giờ máy. Các điều kiện phải cùng thỏa mãn. Esc ở cửa sổ chính xóa bộ lọc và từ khóa.
5. Chọn **Cập nhật vector** sau khi quét tài liệu mới hoặc thay đổi. Nếu chưa có mô hình E5, tải một lần bằng `python scripts/embedding_demo.py --download`.
6. Chọn **Ngữ nghĩa** hoặc **Kết hợp**, nhập truy vấn rồi nhấn Enter. Thứ tự Liên quan xếp điểm cao trước. Kết hợp dùng 80% cosine và 20% độ khớp từ khóa. Điểm này không biểu thị xác suất đáp án đúng.

## Phạm vi và giới hạn

Tìm kiếm, quét và tạo vector chạy ở luồng nền. Thanh chuyển động cho biết tác vụ đang chạy, không đo phần trăm. Hãy chờ quét hoặc cập nhật vector hoàn tất trước khi đóng ứng dụng. Khi dùng AI, E5 nạp lại cho từng truy vấn. GUI hiển thị tối đa 200 kết quả, mỗi tệp một dòng. Kho lớn có thể mất thời gian do duyệt vector và lọc metadata. Hỏi đáp RAG vẫn chạy qua CLI.

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint17.py" -v
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

Trong môi trường Linux dùng chỉ mục tạm, kiểm tra giao diện Tk bằng hai tài liệu mẫu. Mô phỏng lựa chọn thư mục và các hộp xác nhận, thực hiện quét, gắn nhãn, lọc, gỡ nhãn, quét lại và cập nhật vector thật. Truy vấn kết hợp “ý kiến sau buổi trình diễn” với E5 trên CPU xếp BaoCao.pdf trước BienBan.docx. Chưa kiểm tra trên Windows hoặc GPU.
