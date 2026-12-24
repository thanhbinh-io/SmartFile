"""Tạo thư viện tạm độc lập. Mở thư viện này bằng nút Chọn thư mục."""
from pathlib import Path
import tempfile


def create():
    root = Path(tempfile.mkdtemp(prefix="SmartFileDemo08-"))
    text = ("Báo cáo thực tập tuần 3. Nhóm kiểm thử đã thu thập phản hồi sau buổi trình diễn. "
            "Nhóm thống nhất bổ sung bộ lọc tìm kiếm theo loại tệp và theo ngày cập nhật. "
            "Tuần tới nhóm sẽ kiểm tra lại chức năng tìm kiếm trên máy tính cá nhân.")
    for name in ("Báo cáo tuần 3.txt", "Bản sao báo cáo.txt", "Tải xuống lần 2.txt"):
        (root/name).write_text(text,encoding="utf-8")
    (root/"Báo cáo tuần 4.md").write_text(text.replace("tuần 3","tuần 4")+" Đã sửa lỗi.",encoding="utf-8")
    (root/"Biên bản.txt").write_text("Phân công công việc trong nhóm.",encoding="utf-8")
    (root/"Biên bản - Copy.txt").write_bytes((root/"Biên bản.txt").read_bytes())
    return root


if __name__=="__main__":
    import argparse
    import sys
    # Trên Windows, stdout chuyển hướng có thể dùng CP1252.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--activate", action="store_true", help="Quét và chọn thư viện mẫu")
    args = parser.parse_args()
    root = create()
    if args.activate:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
        from smartfile import folders, service
        (root/"Bản sao").mkdir()
        service.index(root)
        folders.save(root, {"Bản sao":"Nơi duyệt bản trùng"}, {})
    print(root)
