"""Lệnh xây dựng và kiểm tra kho vector, không tải mô hình qua mạng."""
from itertools import islice

from . import vector_store as store


def configure(commands):
    vector = commands.add_parser("vector", help="Quản lý vector E5 của thư mục đang chọn")
    actions = vector.add_subparsers(dest="action", required=True)
    actions.add_parser("status", help="Đếm đoạn đã lưu và tệp cần cập nhật")
    build = actions.add_parser("build", help="Chia đoạn và lưu vector từ nội dung đã quét")
    build.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    build.add_argument("--rebuild", action="store_true", help="Tính lại toàn bộ thư mục đang chọn")
    show = actions.add_parser("show", help="Xem trước tối đa 5 đoạn theo mã tệp")
    show.add_argument("id", type=int, metavar="ID")


def run(args):
    if args.action == "show":
        rows = list(islice(store.passages(args.id), 5))
        if not rows:
            raise ValueError("Chưa có đoạn cho mã này. Kiểm tra search, nội dung tệp và vector status.")
        print(f"[{args.id}] {rows[0][1]}")
        for _, _, number, tokens, text, values in rows:
            preview = "".join(ch if ch.isprintable() else " " for ch in text[:180])
            print(f"Đoạn {number} | {tokens} token | {len(values)} chiều")
            print("   ", preview + ("…" if len(text) > 180 else ""))
        return
    if args.action == "build":
        try:
            report = store.build(args.device, rebuild=args.rebuild)
        except ImportError as exc:
            raise RuntimeError(f"Kiểm tra môi trường Python của Sprint 7. {exc}") from exc
        print(f"Tệp cập nhật: {report.updated} | Tệp không đổi: {report.unchanged}")
        print(f"Vector mới: {report.encoded} | Tái sử dụng: {report.reused}")
    root, total, pending, chunks = store.status()
    print("Thư mục:", root)
    print(f"Tệp đọc được: {total} | Cần cập nhật: {pending} | Đoạn đã lưu: {chunks}")
