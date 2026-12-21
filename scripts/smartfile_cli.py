"""Chạy từ thư mục dự án bằng python scripts/smartfile_cli.py --help."""
import argparse
from datetime import datetime
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from smartfile import (
    service, tag_cli, vector_cli, semantic_cli, llm_cli, summary_cli, classification_cli, rag_cli
)


def main() -> int:
    parser = argparse.ArgumentParser(description="SmartFile | Chỉ mục tài liệu cục bộ")
    commands = parser.add_subparsers(dest="cmd", required=True)
    scan = commands.add_parser("scan", help="Lưu tên, đường dẫn và nội dung TXT, Markdown, PDF, DOCX vào SQLite")
    scan.add_argument("folder", type=Path, metavar="FOLDER")
    scan.add_argument("--preview", action="store_true", help="Chỉ liệt kê, không ghi SQLite")
    search = commands.add_parser("search", help="Tìm trong tên, đường dẫn và nội dung TXT, Markdown, PDF, DOCX")
    search.add_argument("query", nargs="?", default="", metavar="QUERY", help="Từ khóa tùy chọn khi đã có bộ lọc")
    search.add_argument("--ext", action="append", default=[], help="Đuôi tệp, lặp để chọn nhiều loại (HOẶC)")
    search.add_argument("--tag", action="append", default=[], help="Nhãn, lặp để yêu cầu đủ các nhãn (VÀ)")
    search.add_argument("--min-size", help="Tối thiểu, ví dụ 512, 10KB hoặc 1MiB")
    search.add_argument("--max-size", help="Tối đa, ví dụ 5MB")
    search.add_argument("--from-date", help="Sửa từ đầu ngày YYYY-MM-DD theo giờ máy")
    search.add_argument("--to-date", help="Sửa đến hết ngày YYYY-MM-DD theo giờ máy")
    search.add_argument("--sort", choices=("relevance", "name", "size", "modified"), default="relevance")
    search.add_argument("--desc", action="store_true", help="Sắp xếp giảm dần")
    search.add_argument("--limit", type=int, help="Số kết quả tối đa")
    search.add_argument("--details", action="store_true", help="Hiện dung lượng và ngày sửa")
    op = commands.add_parser("open", help="Mở bằng mã lấy từ kết quả search trên Windows")
    op.add_argument("id", type=int, metavar="ID")
    op.add_argument("--folder", action="store_true", help="Mở thư mục chứa tệp")
    watch = commands.add_parser("watch", help="Theo dõi một thư mục và cập nhật SQLite")
    watch.add_argument("folder", type=Path, metavar="FOLDER")
    tag_cli.configure(commands)
    vector_cli.configure(commands)
    semantic_cli.configure(commands)
    llm_cli.configure(commands)
    summary_cli.configure(commands)
    classification_cli.configure(commands)
    rag_cli.configure(commands)
    args = parser.parse_args()
    try:
        if args.cmd == "rag":
            rag_cli.run(args)
            return 0
        if args.cmd == "classify":
            classification_cli.run(args)
            return 0
        if args.cmd == "summarize":
            summary_cli.run(args)
            return 0
        if args.cmd == "llm":
            llm_cli.run(args)
            return 0
        if args.cmd == "semantic":
            semantic_cli.run(args)
            return 0
        if args.cmd == "vector":
            vector_cli.run(args)
            return 0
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
            hits = service.find(args.query, ext=args.ext, tag=args.tag,
                                min_size=args.min_size, max_size=args.max_size,
                                from_date=args.from_date, to_date=args.to_date,
                                sort=args.sort, desc=args.desc, limit=args.limit)
            print(f"Kết quả: {len(hits)}")
            for hit in hits:
                kind = {"name": "Tên", "path": "Đường dẫn", "content": "Nội dung", "filter": "Bộ lọc"}[hit.kind]
                print(f"[{hit.id}] {kind} | {hit.path}")
                if args.details:
                    size = f"{hit.size_bytes} B" if hit.size_bytes is not None else "?"
                    try:
                        date = datetime.fromtimestamp(hit.modified_ns // 10**9).isoformat(" ")
                    except (OSError, TypeError, OverflowError, ValueError):
                        date = "?"
                    print(f"    {size} | Sửa lần cuối: {date}")
                if hit.snippet:
                    print(f"    {hit.snippet}")
                if hit.metadata_only:
                    print("    Chỉ có thông tin tệp. Chưa lập chỉ mục nội dung.")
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
