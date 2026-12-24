# SmartFile v1.0.0-rc.1 • Đóng gói và nghiệm thu

Dùng Windows 64-bit, Python 3.12 và PowerShell tại thư mục gốc. Đóng ứng dụng và watcher trước khi cập nhật. Không cần quyền quản trị để chạy ứng dụng. Hai bản dùng chung trạng thái SmartFile của tài khoản. Thử nghiệm trên tài khoản riêng hoặc máy thử với tài liệu mẫu. Sao lưu trạng thái trước khi thử nâng cấp.

## Dựng bản AI với môi trường CUDA đã có

Giữ nguyên PyTorch CUDA đang hoạt động. Các thư viện được liệt kê trong requirements-ai.txt và requirements-desktop.txt. requirements.txt chỉ chứa phần watcher ban đầu. Cài công cụ đóng gói trong môi trường dự án.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements-build.txt
& $py -m pip check
& $py scripts/build_windows.py --ai
```

Chỉ tiếp tục sau mỗi lệnh thành công. Nếu máy mới, cài thêm requirements-ai.txt và PyTorch phù hợp trước khi dựng bản AI. Quá trình đóng gói có thể tốn nhiều GB do DLL CUDA. Tệp trọng số được tách riêng. Chọn thư mục models chứa các thư mục models--Qwen--Qwen2.5-0.5B-Instruct và models--intfloat--multilingual-e5-small. Chỉ chọn mô hình đáng tin cậy. Cấu hình đường dẫn của bản đóng gói lưu ở %LOCALAPPDATA%\SmartFile\model-path.txt. Chọn xong phải mở lại.

## Dựng bản Core độc lập

Dùng một môi trường mới bên ngoài dự án. Chức năng E5 và Qwen cần bản AI. Có thể sử dụng phân loại theo quy tắc.

```powershell
$envCore = Join-Path $env:TEMP ("SmartFileCore-" + [guid]::NewGuid().ToString("N"))
py -3.12 -m venv $envCore
$core = Join-Path $envCore "Scripts\python.exe"
& $core -m pip install -r requirements-desktop.txt -r requirements-build.txt
& $core scripts/build_windows.py
```

## Tệp đầu ra

Mỗi lượt tạo thư mục riêng trong dist. Giữ cả thư mục SmartFile cạnh SmartFile.exe cùng _internal. Không đưa dist lên Git. Trình dựng kiểm tra import và Tk bằng --self-test trước khi gọi Inno Setup 6 nếu tìm thấy ISCC.exe. Có thể chỉ rõ bằng --iscc "C:\Program Files (x86)\Inno Setup 6\ISCC.exe". Nếu chưa có trình biên dịch, chỉ có bản di động. Khi có các tệp .bin, giữ tất cả cạnh Setup.exe. Bộ cài theo tài khoản tạo lối tắt Start, chưa được ký số.

## Nghiệm thu trước phát hành

1. Kiểm tra máy Windows sạch không có Python. Cài mới, mở từ Start khi ngoại tuyến, thử đường dẫn tiếng Việt và khoảng trắng. Kiểm tra chọn thư mục, quét, PDF/DOCX, tìm, nhãn, sao, watcher qua CLI nguồn, chuyển và hoàn tác.
2. Với bản AI, thử thiếu mô hình, chọn cache rồi khởi động lại. Chạy E5, hỏi đáp, chat CPU → CUDA → CPU. Đối chiếu allocated và reserved. Không yêu cầu VRAM giảm về 0. Thử tên thư mục chứa tháng và câu ngày thật qua cả ba nhánh trả lời. Bộ lọc có thể từ chối câu vừa nêu thư mục vừa nêu thời gian.
3. Kiểm tra Caps Lock, DPI 125% và 150%, NTFS junction và symlink nếu có quyền. Dùng thư mục tạm. Thử nâng cấp, gỡ và cài lại, kiểm hash tài liệu và trạng thái trước sau. Trình gỡ không chủ động xóa dữ liệu cá nhân hoặc mô hình.
4. Ghi lỗi và log đã ẩn thông tin riêng. Chưa phát hành stable khi chưa xác minh các luồng này. Self-test chưa kiểm chứng suy luận thật hoặc cài đặt.
