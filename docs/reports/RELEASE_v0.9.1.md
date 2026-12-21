# SmartFile v0.9.1 — Chuẩn bị QA vòng 2

Bản đề xuất sửa lỗi trên mốc v0.9.0. Chưa đủ bằng chứng phát hành v1.0.0.

## Trước khi thử

Đóng các phiên SmartFile, dừng watch. Dùng thư viện mẫu riêng. Sao lưu dữ liệu cá nhân và thư mục trạng thái nếu định thử trên dữ liệu thật. Bộ cập nhật chỉ sao lưu các tệp dự án sắp sửa. Quét lại lần đầu để ghi nhận diện, sau đó tạo lại vector của các đoạn thay đổi. Không tự gán lại nhãn đã mất liên kết.

## Các thay đổi và điều kiện kiểm tra

| QA | Hành vi cần xác nhận |
|---|---|
| 01 | Sau khi chọn B, watcher A từ chối ghi nếu phạm vi đổi. Thử sửa tệp, đổi tên thư mục và kết nối lại sau lỗi. |
| 02 | Quét trước, gắn sao, mở, gắn nhãn và tạo vector. Đổi hoa/thường của tên hoặc thư mục cha rồi quét lại. Đối chiếu ID, sao, lịch sử, nhãn và vector. Cần cùng định danh hệ thống tệp, dung lượng và thời gian sửa. Khi thiếu bằng chứng, không tự ghép hai tên. Thử riêng trên NTFS. |
| 03 | Di chuyển hai tệp độc lập, sửa tệp thứ hai rồi thử hoàn tác từng mục. Chỉ mục đầu được phép. Kiểm tra cả chuỗi A → B → C, đích bị chiếm và lỗi xác minh sau khi chuyển. |
| 04 | Kiểm số tuần trùng số buổi, số khác đơn vị, bảng có câu kết và câu hỏi thiếu dữ kiện. Trích trực tiếp chỉ dành cho một số câu hỏi có đúng một câu nguồn khớp. Đây là quy tắc đơn giản, vẫn cần đọc nguồn. |
| 05–06 | Kiểm tra màu tối, bảng so sánh, hộp thoại, đóng khi quét và lúc AI chạy. Đọc stderr, kiểm tra lại sau khi mở ứng dụng. |
| 07–09 | Giữ PDF mã hóa ở chế độ thông tin tệp. Kiểm tra tệp bị khóa, tệp biến mất lúc đọc và chọn qua Ctrl+K hay Tổng quan khi có hơn 200 tên giống nhau. |
| 10–13 | Thử đề mục đánh số, câu phủ định đơn giản, Ctrl+F và Ctrl+K với Caps Lock, gỡ nhánh khác hoa/thường và đổi tên tệp tại gốc. |
| 14–15 | Thử --help trên bản sao của hai script phụ. Bộ cập nhật giữ nguyên file_watcher.py nếu đã tùy chỉnh. Kiểm tra thông báo khi câu hỏi quá 512 token E5, số lần tải Qwen và VRAM khi đổi thiết bị hoặc thoát chat. |
| 16–18 | Làm tròn tỷ lệ theo phần dư. Thử cửa sổ 930×590 ở DPI 125% và 150%. Bản trùng di chuyển trong thư viện vẫn chiếm dung lượng và vẫn được đếm. |
| Bổ sung | Kiểm tra ngưỡng 64 MiB, hai phiên mở lần đầu, khóa SQLite. Ngưỡng theo dung lượng tệp gốc chưa bảo đảm giới hạn bộ nhớ khi giải nén hoặc phân tích PDF. |

## Kiểm thử lại

Chạy ở thư mục dự án trong môi trường ảo. Hai lần đánh giá dùng tệp mới trong thư mục tạm để bảo toàn CSV cũ.

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py" -v
$run = [guid]::NewGuid().ToString('N')
python scripts/smartfile_cli.py rag evaluate --device cpu --csv "$env:TEMP/SmartFile-$run-cpu.csv"
python scripts/smartfile_cli.py rag evaluate --device cuda --csv "$env:TEMP/SmartFile-$run-cuda.csv"
```

Các bài unit test dùng dữ liệu tạm. Một số bài mô phỏng mô hình, đặc biệt ca kiểm tra sáu câu dùng văn bản trích thực và bản nháp giả. Chạy riêng hai lệnh đánh giá để đo kết quả Qwen và E5 thật. Mục tiêu cho mẫu cố định là ba câu trả lời có căn cứ và ba lần từ chối đúng. Đối chiếu từng nguồn và ghi lại mọi ca bỏ qua. Chạy lại 14 ca từng thất bại, tám luồng E2E và thử nâng cấp trên bản sao trước khi chốt phiên bản.
