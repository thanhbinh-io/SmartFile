"""Chạy từ thư mục dự án bằng python scripts/smartfile_cli.py --help."""
import argparse
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from smartfile import service, tag_cli


def main() -> int:
    parser = argparse.ArgumentParser(description="SmartFile | Chỉ mục tài liệu cục bộ")
    commands = parser.add_subparsers(dest="cmd", required=True)
    scan = commands.add_parser("scan", help="Lưu tên, đường dẫn và nội dung TXT, Markdown, PDF, DOCX vào SQLite")
    scan.add_argument("folder", type=Path, metavar="FOLDER")
    scan.add_argument("--preview", action="store_true", help="Chỉ liệt kê, không ghi SQLite")
    search = commands.add_parser("search", help="Tìm trong tên, đường dẫn và nội dung TXT, Markdown, PDF, DOCX")
    search.add_argument("query", metavar="QUERY")
    op = commands.add_parser("open", help="Mở bằng mã lấy từ kết quả search trên Windows")
    op.add_argument("id", type=int, metavar="ID")
    op.add_argument("--folder", action="store_true", help="Mở thư mục chứa tệp")
    watch = commands.add_parser("watch", help="Theo dõi một thư mục và cập nhật SQLite")
    watch.add_argument("folder", type=Path, metavar="FOLDER")
    tag_cli.configure(commands)
    args = parser.parse_args()
    try:
        if args.cmd == "tag":
            tag_cli.run(args)
            return 0
        if args.cmd == "watch":
            try:
                from smartfile.watcher import watch_folder
            except ModuleNotFoundError as exc:
                if exc.name != "watchdog":
                    raise
                parser.error("Cài thư viện bằng python -m pip install watchdog==7.1.1")
            try:
                watch_folder(args.folder)
            except KeyboardInterrupt:
                print("\nĐã dừng theo dõi.")
            return 0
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
            for item, notice in report.notices.items():
                print(f"Lưu ý | {item} — {notice}", file=sys.stderr)
            for item, error in report.errors.items():
                print(f"{item} — {error}", file=sys.stderr)
            return 1 if report.errors else 0
        if args.cmd == "search":
            hits = service.find(args.query)
            print(f"Kết quả: {len(hits)}")
            for hit in hits:
                kind = {"name": "Tên", "path": "Đường dẫn", "content": "Nội dung"}[hit.kind]
                print(f"[{hit.id}] {kind} | {hit.path}")
                if hit.snippet:
                    print(f"    {hit.snippet}")
                if hit.read_error:
                    print("    Chưa đọc được nội dung. Kiểm tra tệp và quét lại.")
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
