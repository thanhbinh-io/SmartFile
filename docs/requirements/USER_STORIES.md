# SmartFile — User Stories cho V0.1

Bản dự thảo ngày 16/12/2026 · [Đặc tả yêu cầu](SRS.md)

**Mục tiêu phiên bản** — Người dùng Windows tìm và mở đúng tài liệu gốc mà vẫn giữ cách tổ chức thư mục của mình. Các ví dụ dùng bộ tệp mẫu ở mục 4 của SRS. Khôi phục bộ mẫu trước mỗi kịch bản độc lập.

| Mã | Việc người dùng muốn làm | Yêu cầu |
|---|---|---|
| US-01 | Chọn phạm vi tìm kiếm | FR-01 |
| US-02 | Tìm theo tên hoặc đường dẫn | FR-02 |
| US-03 | Tìm theo câu chữ còn nhớ | FR-03, FR-02 |
| US-04 | Mở đúng bản gốc | FR-04 |
| US-05 | Tìm được nội dung mới nhất | FR-05 |
| US-06 | Tìm đúng vị trí sau khi sắp xếp lại | FR-05 |
| US-07 | Quét lại sau thời gian tắt ứng dụng | FR-01, FR-05 |
| US-08 | Tiếp tục tìm khi một tệp gặp lỗi | FR-06, FR-03 |
| US-09 | Giữ chỉ mục khi ổ đĩa mất kết nối | FR-06, FR-05 |

## US-01 · Chọn phạm vi tìm kiếm

Là người lưu tài liệu học tập và tài liệu riêng trên cùng một máy, tôi muốn chọn thư mục để SmartFile chỉ tìm trong phạm vi tôi cho phép.

- Khi tôi chọn thư mục mẫu và quét, cả ba tệp trong thư mục gốc và các thư mục con đều có trong chỉ mục.
- Khi tôi quét lại mà không thay đổi dữ liệu, mỗi đường dẫn vẫn chỉ xuất hiện một lần.
- Nếu một liên kết trỏ ra ngoài thư mục đã chọn, tài liệu ở đích không xuất hiện trong kết quả.

## US-02 · Tìm theo tên hoặc đường dẫn

Là sinh viên, tôi muốn tìm theo phần tên tệp hoặc tên thư mục còn nhớ để nhanh chóng thu hẹp danh sách tài liệu.

- Khi tôi tìm `scrum.md`, hệ thống trả về cả hai tệp `Scrum.md` và hiển thị đường dẫn đầy đủ của từng tệp.
- Khi tôi tìm `TUAN3`, chỉ tệp trong thư mục `ThucTap/Tuan3` khớp.
- Nếu một tệp khớp tên và tệp khác chỉ khớp thư mục, tệp khớp tên đứng trước.

## US-03 · Tìm theo câu chữ còn nhớ

Là người ôn tập Agile, tôi muốn tìm bằng một cụm từ trong bài và xem đoạn trích để nhận ra tài liệu dù đã quên tên.

- Khi tôi tìm `Agile`, kết quả có `ThucTap/Tuan3/Scrum.md` kèm đoạn trích chứa từ đó.
- Khi tôi tìm `tuần thực tập`, kết quả có `GhiChu.txt` và đoạn trích giữ đúng dấu tiếng Việt.
- Khi thêm `Agile.md` và `Agile/BaiHoc.txt` với nội dung trống, thứ tự tìm `Agile` là tệp khớp tên, tệp chỉ khớp thư mục, rồi tệp chỉ khớp nội dung.

## US-04 · Mở đúng bản gốc

Là người có nhiều tài liệu trùng tên, tôi muốn mở tệp hoặc thư mục chứa nó từ kết quả để kiểm tra đúng bản mình cần.

- Khi tôi mở kết quả `OnTap/Scrum.md`, nội dung nói về các vai trò trong Scrum.
- Khi tôi chọn mở thư mục chứa bản thực tập, File Explorer mở đúng thư mục `ThucTap/Tuan3`.
- Nếu tệp biến mất sau khi danh sách hiển thị, ứng dụng báo không tìm thấy và cho phép quét lại. Ứng dụng không tự mở tệp cùng tên ở nơi khác.

## US-05 · Tìm được nội dung mới nhất

Là người thường xuyên cập nhật ghi chú, tôi muốn tìm được phần vừa viết mà không cần quét lại thủ công.

- Khi tôi thêm `NhatKy.txt` chứa “Họp đầu tuần”, tôi tìm thấy tệp theo tên và cụm từ sau khi hệ thống xử lý sự kiện.
- Khi tôi thay toàn bộ nội dung bằng “Họp cuối tuần”, cụm mới khớp, cụm cũ không còn trả về tệp đó.

## US-06 · Tìm đúng vị trí sau khi sắp xếp lại

Là người tổ chức tài liệu bằng File Explorer, tôi muốn kết quả theo kịp các lần đổi tên, di chuyển và xóa tệp để tránh mở đường dẫn cũ.

- Sau khi tôi đổi `GhiChu.txt` thành `TongKet.txt` và hệ thống đồng bộ, chỉ tên mới tìm được tệp.
- Sau khi tôi chuyển tệp vào `OnTap`, kết quả chỉ còn một đường dẫn đến `OnTap/TongKet.txt`.
- Sau khi tôi xóa tệp mẫu và hệ thống đồng bộ, cả tên lẫn nội dung đều không còn trả về tệp đó.

## US-07 · Quét lại sau thời gian tắt ứng dụng

Là người vẫn chỉnh sửa tài liệu khi SmartFile đóng, tôi muốn chủ động quét lại để cập nhật những thay đổi bị bỏ sót.

- Khi ứng dụng tắt, tôi thêm một tệp, sửa một tệp và xóa một tệp mẫu khác. Sau khi mở lại và quét, chỉ mục phản ánh đủ ba thay đổi.
- Khi quét lần nữa, số kết quả và các đường dẫn không thay đổi.

## US-08 · Tiếp tục tìm khi một tệp gặp lỗi

Là người lưu nhiều loại tài liệu, tôi muốn biết tệp nào chưa tìm được theo nội dung để vẫn có thể tìm theo tên.

- Khi một tệp TXT liệt kê được tên nhưng bị chặn đọc, các tệp còn lại vẫn được quét và ứng dụng báo một tệp gặp lỗi.
- Tìm đúng tên vẫn trả về tệp bị chặn với trạng thái chưa đọc được nội dung.
- Sau khi quyền đọc được khôi phục và tôi quét lại, có thể tìm theo nội dung tệp.

## US-09 · Giữ chỉ mục khi ổ đĩa mất kết nối

Là người lưu tài liệu trên ổ ngoài, tôi muốn SmartFile nhận biết khi ổ tạm ngắt kết nối để không phải lập lại chỉ mục từ đầu vì một lần quét lỗi.

- Nếu thư mục gốc không truy cập được, ứng dụng báo rõ tình trạng và giữ chỉ mục cũ. Lần quét lỗi không được coi là một lần quét thành công với không tệp.
- Sau khi kết nối lại và quét, các đường dẫn được đối chiếu với dữ liệu hiện tại, không tạo bản ghi trùng.

## Điều kiện hoàn thành chung

- Chạy được các kịch bản liên quan trên Windows khi ngắt mạng và chưa nạp LLM.
- Không gửi nội dung ra ngoài. Quét và tìm kiếm giữ nguyên tên, đường dẫn và nội dung của bản gốc.
- Dùng dữ liệu giả cho kiểm thử. Loại tài liệu cá nhân, chỉ mục và nhật ký khỏi Git.
- Mỗi câu chuyện có kiểm thử hoặc biên bản chạy ghi rõ dữ liệu đầu vào, kết quả mong đợi và kết quả thực tế.
