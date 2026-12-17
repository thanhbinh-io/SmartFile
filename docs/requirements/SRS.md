# SmartFile — Đặc tả yêu cầu phần mềm

Bản dự thảo 0.1 · 16/12/2026 · Căn cứ vào `PROJECT_CONTEXT.md`

## 1. Mục tiêu

Người dùng Windows muốn giữ tài liệu trong cây thư mục mình chọn và tìm lại cùng một bản gốc theo tên, đường dẫn hoặc nội dung. Ví dụ, người dùng lưu bài Scrum trong thư mục thực tập và vẫn tìm thấy bài đó khi ôn Agile.

Tài liệu này mô tả hành vi cần xây dựng và cách kiểm tra. Phạm vi phiên bản đầu là đề xuất để triển khai từng bước.

## 2. Phiên bản đầu — Tìm và mở bản gốc

Đề xuất bắt đầu với một thư mục do người dùng chọn và các thư mục con. Hỗ trợ tìm theo tên và đường dẫn cho mọi tệp thông thường, tìm trong nội dung cho tệp TXT và Markdown mã hóa UTF-8. Người dùng vẫn sắp xếp tệp bằng File Explorer.

| Mã | Yêu cầu | Tiêu chí nghiệm thu |
|---|---|---|
| FR-01 | Chọn thư mục và lập chỉ mục cục bộ | Quét hai lần cùng thư mục chỉ tạo một kết quả cho mỗi đường dẫn. Bỏ qua liên kết đi ra ngoài phạm vi đã chọn. |
| FR-02 | Tìm theo tên và đường dẫn | Không phân biệt chữ hoa, chữ thường. Nếu cùng khớp, ưu tiên tên tệp, sau đó đường dẫn, rồi nội dung. |
| FR-03 | Tìm cụm từ trong nội dung | Với TXT và Markdown, hiển thị đoạn trích chứa cụm từ khớp. Tệp không đọc được vẫn có thể tìm theo tên. |
| FR-04 | Mở đúng bản gốc | Mỗi kết quả có tên và đường dẫn đầy đủ. Người dùng có thể mở tệp hoặc thư mục chứa nó. Nếu tệp đã biến mất, hệ thống báo rõ và cho phép quét lại. |
| FR-05 | Đồng bộ khi thêm, sửa, di chuyển, đổi tên hoặc xóa | Sau khi xử lý sự kiện, đường dẫn và nội dung cũ hết hiệu lực. Quét lại thủ công khôi phục các thay đổi bị bỏ sót khi ứng dụng tắt. |
| FR-06 | Xử lý lỗi khi quét | Nếu một tệp bị khóa hoặc không đọc được, tiếp tục quét các tệp còn lại và thông báo số tệp gặp lỗi. Nếu thư mục gốc tạm mất kết nối, báo lỗi và giữ chỉ mục để đối chiếu khi kết nối lại. |

## 3. Ràng buộc

- **Bảo toàn dữ liệu.** Phiên bản đầu chỉ đọc bản gốc. Quét, tìm và xây dựng lại chỉ mục không được sửa nội dung, đổi tên, di chuyển hay xóa tệp.
- **Quyền riêng tư.** Quét và tìm hoạt động khi ngắt mạng, không cần tải LLM. Không gửi nội dung ra ngoài khi chưa có đồng ý rõ ràng. Loại dữ liệu cá nhân, chỉ mục, mô hình và nhật ký khỏi Git.
- **Khả năng phục hồi.** Có thể xây lại chỉ mục từ bản gốc. Khi bổ sung nhãn thủ công, lưu riêng lựa chọn của người dùng để tránh mất nhãn khi lập lại chỉ mục.
- **Môi trường.** Windows, Python 3.12.10, RAM khoảng 20 GB. Thử nghiệm AI tham chiếu dùng RTX 2050 4 GB. Chưa chốt giao diện, cơ sở dữ liệu hoặc mô hình dùng trong sản phẩm.

## 4. Kịch bản nghiệm thu đầu tiên

Tạo bộ dữ liệu giả trong một thư mục thử nghiệm riêng. Chọn thư mục đó làm phạm vi quét.

| Đường dẫn tương đối | Nội dung mẫu |
|---|---|
| ThucTap/Tuan3/Scrum.md | Nhóm áp dụng Agile và ghi nhận phản hồi. |
| OnTap/Scrum.md | Các vai trò trong Scrum. |
| GhiChu.txt | Tổng kết tuần thực tập. |

1. Tìm `scrum.md`. Kết quả có hai tệp cùng tên với hai đường dẫn khác nhau. Mở từng kết quả để kiểm tra nội dung.
2. Tìm `Tuan3` rồi tìm `Agile`. Cả hai truy vấn đều trả về tệp trong thư mục thực tập. Truy vấn thứ hai có đoạn trích chứa từ khóa.
3. Trong File Explorer, đổi tên `GhiChu.txt` thành `TongKet.txt`. Sau khi đồng bộ, chỉ tên mới cho ra kết quả.
4. Sửa nội dung tệp vừa đổi tên, rồi chuyển tệp vào `OnTap`. Kiểm tra nội dung mới và đường dẫn mới. Xóa tệp mẫu này và kiểm tra kết quả biến mất.
5. Tắt ứng dụng, thêm một tệp mẫu, sau đó mở lại và quét lại khi ngắt mạng. Kiểm tra tệp mới xuất hiện, hai tệp Scrum vẫn nguyên vẹn và không có kết quả trùng.

## 5. Các giai đoạn tiếp theo

| Khả năng | Cách kiểm tra |
|---|---|
| Đọc PDF và tài liệu văn phòng | Tìm một cụm từ trong tài liệu có văn bản và mở đúng nguồn. Báo rõ khi chưa trích xuất được nội dung. |
| Gợi ý vị trí lưu và nhãn | Hiển thị lý do, cho phép duyệt, sửa hoặc hủy. Hủy đề xuất giữ nguyên bản gốc. Mọi thay đổi bản gốc cần xác nhận rõ ràng. |
| Tìm kiếm ngữ nghĩa | Truy vấn về việc điều chỉnh công việc sau phản hồi tìm được đoạn nói về Feedback Loop, kèm nguồn. |
| Hỏi đáp có dẫn nguồn | Mỗi câu trả lời có đoạn trích kiểm chứng được. Nếu tài liệu chỉ nêu ngôn ngữ Python, khi hỏi về cơ sở dữ liệu phải báo thiếu thông tin. |

Chưa đưa đồng bộ đám mây và cộng tác nhiều người vào phạm vi hiện tại.

## 6. Đánh giá

- Đo thời gian tìm kiếm và tỷ lệ truy vấn có ít nhất một tài liệu đúng trong 5 kết quả đầu. Ghi kèm số tệp và số truy vấn. Đặt ngưỡng hiệu năng sau khi có số đo ban đầu.
- Khi có gợi ý, đo tỷ lệ người dùng chấp nhận nguyên trạng trên tổng số đề xuất đã đánh giá.
- Khi có hỏi đáp, kiểm tra độ chính xác của trích dẫn và tỷ lệ từ chối đúng trên nhóm câu hỏi thiếu dữ kiện. Giữ trường hợp nhầm Python thành cơ sở dữ liệu từ Notebook 03 làm ca kiểm thử hồi quy.
