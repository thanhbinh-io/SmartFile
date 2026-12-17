# SmartFile V0.1 — Luồng dữ liệu

## Quét và đối chiếu · UC-01, UC-04, UC-05

```mermaid
flowchart TD
  A["Quét hoặc nhận sự kiện"] --> B{"Gốc truy cập được?"}
  B -->|Không| C["Báo lỗi và giữ chỉ mục"]
  B -->|Có| D["Duyệt vùng được phép"]
  D --> E{"Đủ dữ liệu đối chiếu?"}
  E -->|Có| F["Cập nhật và gỡ mục đã mất"]
  E -->|Một phần| G["Giữ nhánh lỗi, cập nhật vùng đã xác minh"]
  F --> H["Ghi giao dịch và báo kết quả"]
  G --> H
```

Trước khi ghi, xác minh gốc vẫn truy cập được. Nếu gốc mất kết nối giữa lượt quét, hủy lượt đó. Khi nhận một sự kiện đơn lẻ, chỉ đối chiếu đường dẫn liên quan. Chỉ quét toàn bộ thành công mới cập nhật mốc quét hoàn tất.

## Tìm và mở · UC-02, UC-03

1. Người dùng nhập `scrum.md`. Nếu chuỗi chỉ có khoảng trắng, yêu cầu nhập lại.
2. Chuẩn hóa chuỗi và tìm trong gốc đang chọn. Tên được ưu tiên hơn đường dẫn và nội dung.
3. Hiển thị hai đường dẫn riêng. Người dùng chọn `OnTap/Scrum.md`.
4. Xác minh lại đường dẫn thuộc gốc đang chọn, tồn tại và được phép mở. Nếu hợp lệ, mở tài liệu hoặc thư mục chứa nó. Nếu tệp biến mất, báo lỗi và cho phép quét lại.

## Kiểm thử đầu cuối

Dùng bộ mẫu trong [SRS mục 4](../requirements/SRS.md). Khôi phục bộ mẫu trước từng ca.

| Ca | Thao tác | Kết quả mong đợi |
|---|---|---|
| T01 | Quét hai lần | Ba đường dẫn duy nhất |
| T02 | Tìm scrum.md rồi TUAN3 | Lần lượt hai và một kết quả |
| T03 | Di chuyển bản OnTap sau khi tìm rồi mở kết quả cũ | Báo lỗi, không mở bản ThucTap |
| T04 | Tìm Agile và tuần thực tập | Đoạn trích đúng dấu trong hai tệp tương ứng |
| T05 | Chặn đọc một tệp nhưng vẫn cho liệt kê tên | Vẫn tìm được theo tên, có thông báo lỗi đọc |
| T06 | Tắt ứng dụng, thay đổi tệp, mở lại và quét | Kết quả phản ánh dữ liệu mới |
| T07 | Đổi tên, di chuyển và xóa tệp khi ứng dụng chạy | Từng đường dẫn cũ hết hiệu lực sau xử lý |
| T08 | Ngắt ổ trước khi quét, sau đó kết nối lại | Giữ chỉ mục lúc lỗi và đồng bộ lại mà không nhân đôi |
| T09 | Thêm liên kết trỏ ra ngoài gốc | Tệp ngoài phạm vi không được đọc hoặc hiển thị |

Đây là các ca dự kiến cho ứng dụng. Ghi kết quả thực tế khi triển khai từng Sprint.
