"""Chạy từ thư mục dự án bằng python scripts/smartfile_cli.py --help."""
import argparse
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from smartfile import service


def main() -> int:
    parser = argparse.ArgumentParser(description="SmartFile | Chỉ mục tài liệu cục bộ")
    commands = parser.add_subparsers(dest="cmd", required=True)
    scan = commands.add_parser("scan", help="Quét thư mục và cập nhật chỉ mục")
    scan.add_argument("folder", type=Path, metavar="FOLDER")
    scan.add_argument("--preview", action="store_true", help="Chỉ liệt kê, không ghi SQLite")
    search = commands.add_parser("search", help="Tìm theo tên hoặc đường dẫn tương đối")
    search.add_argument("query", metavar="QUERY")
    op = commands.add_parser("open", help="Mở bằng mã lấy từ kết quả search trên Windows")
    op.add_argument("id", type=int, metavar="ID")
    op.add_argument("--folder", action="store_true", help="Mở thư mục chứa tệp")
    args = parser.parse_args()
    try:
        if args.cmd == "scan":
            report = service.index(args.folder, preview=args.preview)
            print("Thư mục:", report.root)
            if args.preview:
                print("Xem trước | Không ghi SQLite")
                for item in report.files:
                    print(f"{item.size:>10} B  {item.relative}")
            else:
                print("Đã cập nhật chỉ mục cục bộ.")
            print(f"Tệp: {len(report.files)} | Bỏ qua: {report.skipped} | Lỗi: {len(report.errors)}")
            for item, error in report.errors.items():
                print(f"{item} — {error}", file=sys.stderr)
            return 1 if report.errors else 0
        if args.cmd == "search":
            hits = service.find(args.query)
            print(f"Kết quả: {len(hits)}")
            for hit in hits:
                kind = "Tên" if hit.by_name else "Đường dẫn"
                print(f"[{hit.id}] {kind} | {hit.path}")
        else:
            print(service.open_hit(args.id, folder=args.folder))
    except (OSError, ValueError, sqlite3.Error, RuntimeError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        if args.cmd == "open":
            print("Kiểm tra đường dẫn và ứng dụng mặc định, sau đó quét lại nếu cần.",
                  file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
