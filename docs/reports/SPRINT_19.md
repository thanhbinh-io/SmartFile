# Sprint 19 · Cấu trúc lưu trữ theo thư viện

## Mục tiêu

Người dùng chọn cây thư mục và mô tả nội dung phù hợp cho mỗi mục. Cấu trúc lưu theo đường dẫn thư viện, độc lập với các nhãn và chỉ mục tìm kiếm. Đây là dữ liệu do người dùng nhập, cần sao lưu cùng nhãn.

## Dùng thử

1. Mở SmartFile bằng `python scripts/smartfile_gui.py`. Chọn thư mục thử nghiệm riêng và xác nhận quét. Việc chọn thư mục thay đổi phạm vi của cả CLI và GUI.
2. Mở **Cấu trúc lưu trữ**. Nhập đường dẫn tương đối như `Thực tập/Báo cáo tuần` và mô tả, rồi nhấn **Cập nhật bản nháp** sau mỗi lần nhập. Cấp cha thiếu được bổ sung tự động. Chọn một mục để sửa mô tả hoặc dùng **+ Cấp con**. Nếu đổi đường dẫn, chương trình thêm mục mới và giữ mục cũ.
3. Có thể dùng **Chọn thư mục có sẵn** để điền đường dẫn của một thư mục con hiện hữu. Nhấn **Cập nhật bản nháp** để đưa nó vào cây. Chương trình không tự nhập toàn bộ thư mục con.
4. **Lưu cấu trúc** ghi bản nháp vào `%LOCALAPPDATA%\SmartFile\folders.sqlite3`. Dữ liệu vẫn còn khi khởi động lại. Có thể dừng ở đây.
5. **Xem trước và tạo** liệt kê các thư mục còn thiếu. Kiểm tra đường dẫn thư viện và danh sách trước khi chọn **Xác nhận tạo**. Nút **Hủy** đóng phần xem trước và giữ cấu trúc đã lưu.
6. **Gỡ nhánh khỏi cấu trúc** chỉ gỡ mục và các mục con khỏi bản nháp. Lưu để cập nhật danh sách. Không xóa tệp hay thư mục trên đĩa. **Tải lại** kiểm tra lại trạng thái các đường dẫn trong cây.

## Phạm vi và giới hạn

Ứng dụng từ chối đường dẫn tuyệt đối, thành phần đi ngược cây, tên thiết bị Windows và ký tự không hợp lệ. Tệp trùng tên, liên kết và điểm nối bị chặn khi phát hiện. Khi thư mục đang chọn hoặc danh sách cần tạo thay đổi, hãy xem trước lại. Nếu mất quyền ghi giữa chừng, các thư mục đã tạo vẫn còn. Kiểm tra lại trước khi tiếp tục. Tránh sửa cây đồng thời bằng chương trình khác trong lúc tạo.

Giai đoạn này chưa di chuyển hoặc đổi tên tệp, chưa tự gợi ý nơi lưu. Thư viện chính liệt kê tệp nên thư mục rỗng mới tạo sẽ hiển thị trong trình soạn cấu trúc và File Explorer.

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint19.py" -v
```

14 kiểm thử mới và toàn bộ 212 kiểm thử đạt trên Linux. Đã chạy thử cửa sổ Tk trên thư mục tạm với 8 mục và một thư mục có sẵn. Sau xác nhận, ứng dụng tạo 7 thư mục. Chưa kiểm thử trên Windows. Ca tạo liên kết có thể bị bỏ qua khi tài khoản thiếu quyền.
