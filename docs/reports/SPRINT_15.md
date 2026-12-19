# Sprint 15 · Đánh giá hỏi đáp có nguồn

## Chạy thử

Trong môi trường ảo SmartFile đã có E5, Qwen và thư viện đọc PDF, DOCX, chạy từ thư mục gốc dự án.

```powershell
python scripts/smartfile_cli.py rag evaluate --help
python scripts/smartfile_cli.py rag evaluate --csv ".\experiments\results\07_rag_evaluation.csv"
```

Khi chạy lại, bỏ tùy chọn `--csv` hoặc chọn tên khác. Có thể dùng `--device cpu` hoặc `--device cuda`. Dùng `--top-k 1` để chỉ cho phép một đoạn. Mặc định dùng hai đoạn. Nếu thay đổi số đoạn, hãy ghi lại cấu hình khi so sánh kết quả.

CLI sao chép BaoCao.pdf và BienBan.docx từ bộ mẫu Sprint 4, lập chỉ mục tạm, lần lượt truy hồi và trả lời sáu câu hỏi. Không cần chọn lại thư mục, gắn nhãn hoặc chạy vector build trước. Mô hình dùng bộ nhớ đệm của dự án. Hãy chạy lệnh trong một tiến trình CLI riêng vì lúc đánh giá, biến LOCALAPPDATA của tiến trình tạm thời trỏ sang thư mục kiểm thử. Khi hoàn tất hoặc gặp lỗi, lệnh khôi phục biến này và dọn dữ liệu tạm.

## Các chỉ số

| Chỉ số | Cách đọc |
|---|---|
| Top-1 | Trong ba câu có đáp án, bao nhiêu lần tệp đúng đứng đầu? |
| Hit@k | Tệp đúng có trong k kết quả đầu hay không? Với hai tệp, mỗi tệp một đoạn, Top-2 luôn chứa cả hai. Ưu tiên xem Top-1. |
| Đúng đáp án và nguồn | Câu trả lời khớp đáp án mẫu sau chuẩn hóa, mã dẫn hợp lệ, đúng tệp và đoạn chứa cụm bằng chứng. |
| Dẫn đúng bằng chứng | Chỉ xét những câu hệ thống đã trả lời. Đoạn tham khảo khi từ chối không được tính là câu trả lời. |
| Từ chối đúng | Trong ba câu thiếu dữ kiện, hệ thống đã tránh đưa ra đáp án bao nhiêu lần? |

CSV ghi từng câu, đáp án chuẩn, tệp truy hồi theo thứ tự, chế độ xử lý, phản hồi, kết quả chấm và số giây truy hồi cùng trả lời. Ô trống ở cột điểm nghĩa là chỉ số không áp dụng. Không tính thời gian lập chỉ mục ban đầu. Nếu tài liệu mẫu thiếu, đọc lỗi hoặc không truy hồi đủ đoạn, lệnh dừng thay vì tính thành một lần từ chối đúng.

## Kiểm soát suy diễn

Với câu hỏi có “bao nhiêu” hoặc “mấy”, bộ đối chiếu yêu cầu thêm dấu hiệu số lượng trong văn bản. Đây là phép lọc đơn giản. Một con số khác chủ đề vẫn có thể lọt qua, trong khi một cách ghi số khác có thể bị bỏ sót. Cách chấm khớp câu nghiêm ngặt cũng có thể loại câu diễn đạt tương đương. Không dùng sáu câu mẫu để suy rộng cho kho tài liệu cá nhân.

## Kiểm thử

```powershell
python -m unittest discover -s tests/unit -p "test_sprint*.py"
```

166 kiểm thử đạt trên Linux, gồm 9 kiểm thử mới về cách chấm, kiểm tra nguồn, số lượng, khôi phục môi trường, xuất CSV và CLI.

## Chạy ngoại tuyến trên CPU Linux

Bộ mẫu trả về đúng tệp ở vị trí đầu 3/3 lần. Có 1/3 câu có đáp án được trả lời đúng kèm nguồn, với bằng chứng đúng 1/1 lần trả lời. Câu này dùng bảng phân công. Hai câu về kế hoạch họp và thời điểm ghi nhận phản hồi chỉ hiện đoạn tham khảo vì bản nháp Qwen chưa xác minh được. Cả 3/3 câu thiếu thông tin đều được từ chối. Hướng cải thiện tiếp theo là trích đúng câu từ đoạn đã tìm thấy và kiểm tra bằng tập câu hỏi khác. Chưa kiểm thử trên GPU Windows.
