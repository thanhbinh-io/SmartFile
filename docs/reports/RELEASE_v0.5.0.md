# SmartFile v0.5.0 · Hỏi đáp tài liệu có nguồn

## Phạm vi

| Sprint | Lệnh | Hành vi |
|---|---|---|
| [13](SPRINT_13.md) | `rag context` | Chọn đoạn, lọc theo nhãn hoặc loại tệp và tính ngân sách đầu vào. |
| [14](SPRINT_14.md) | `rag ask` | Đọc bảng phân công hoặc đối chiếu bản nháp với các đoạn đã truy hồi. |
| [15](SPRINT_15.md) | `rag evaluate` | Tạo chỉ mục tạm, chấm sáu câu hỏi và xuất CSV tùy chọn. |

## Kiểm chứng trên bộ mẫu Sprint 4

Lượt chạy trên CPU Linux sử dụng multilingual-e5-small, Qwen2.5-0.5B-Instruct và hai đoạn từ BienBan.docx cùng BaoCao.pdf. Mỗi truy vấn lấy tối đa hai đoạn. Với bộ mẫu này, Top-1 hữu ích hơn Top-2 vì cả kho chỉ có hai đoạn.

| Phép đo | Kết quả |
|---|---|
| Đúng tệp ở vị trí đầu | 3/3 câu có đáp án |
| Đúng đáp án và nguồn | 1/3 câu có đáp án |
| Dẫn đúng bằng chứng | 1/1 câu thực sự trả lời |
| Từ chối đúng | 3/3 câu thiếu thông tin |

Câu trả lời đúng lấy trực tiếp từ bảng phân công. Hai câu về kế hoạch cuộc họp và thời điểm ghi nhận phản hồi có đúng tệp nhưng bản nháp chưa được xác minh. Các câu hỏi về doanh thu, giám đốc và số thành viên đều được từ chối. Mẫu nhỏ và cách khớp câu nghiêm ngặt hạn chế khả năng khái quát kết quả. Chưa có kết quả đánh giá CUDA được xác nhận.

## Kiểm thử và tái lập

Linux đạt 166/166 kiểm thử. Lần chạy Windows báo OK với một ca bỏ qua. Kết quả kiểm thử phần mềm và độ chính xác hỏi đáp được đo riêng.

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
python scripts/smartfile_cli.py rag evaluate --device cpu
```

Giữ môi trường v0.4.0 và hai mô hình trong bộ nhớ đệm. Lệnh đánh giá giữ nguyên chỉ mục cá nhân. Khi cần lưu CSV, thêm `--csv` với đường dẫn mới. Khi hỏi trên dữ liệu cá nhân, hãy đọc lại tệp gốc trước khi dùng câu trả lời, nhất là bảng có ô gộp hoặc ô trống.
