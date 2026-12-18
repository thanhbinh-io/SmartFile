"""Xem các đoạn và nguồn trước bước sinh câu trả lời."""
import sys
from .rag import context


def configure(commands):
    rag = commands.add_parser("rag", help="Truy hồi ngữ cảnh có nguồn")
    actions = rag.add_subparsers(dest="action", required=True)
    cmd = actions.add_parser("context", help="Xem đoạn trích và đo số token đầu vào cho Qwen")
    cmd.add_argument("question", metavar="QUESTION")
    cmd.add_argument("--top-k", type=int, default=3, help="Tối đa 1–20 đoạn, mặc định 3")
    cmd.add_argument("--per-file", type=int, default=2, help="Giới hạn đoạn mỗi tệp, mặc định 2")
    cmd.add_argument("--budget", type=int, default=2048, help="Giới hạn toàn bộ đầu vào Qwen, tối đa 2048")
    cmd.add_argument("--min-score", type=float, help="Điểm tối thiểu từ -1 đến 1")
    cmd.add_argument("--ext", action="append", default=[], help="Loại tệp, lặp để chọn nhiều loại")
    cmd.add_argument("--tag", action="append", default=[], help="Yêu cầu đủ các nhãn")
    modes = cmd.add_mutually_exclusive_group()
    modes.add_argument("--hybrid", dest="hybrid", action="store_true", help="Kết hợp từ và nghĩa (mặc định)")
    modes.add_argument("--semantic-only", dest="hybrid", action="store_false", help="Chỉ dùng cosine")
    cmd.set_defaults(hybrid=True)
    cmd.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto", help="Thiết bị chạy E5")
    cmd.add_argument("--show-prompt", action="store_true", help="Xem chỉ dẫn và dữ liệu đầu vào")


def visible(value):
    return "".join(c if c.isprintable() else " " for c in str(value))


def run(args):
    result = context.build(args.question, top_k=args.top_k, per_file=args.per_file,
                           budget=args.budget, hybrid=args.hybrid, min_score=args.min_score,
                           ext=args.ext, tag=args.tag, device=args.device)
    print("Thư mục:", visible(result.root))
    if result.pending:
        print(f"Có {result.pending} tệp cần cập nhật. Chạy vector build.", file=sys.stderr)
    if result.skipped_stale:
        print(f"Bỏ qua {result.skipped_stale} đoạn không xác minh được. Chạy scan rồi vector build.",
              file=sys.stderr)
    if result.skipped_size:
        print(f"Bỏ qua {result.skipped_size} đoạn vượt ngân sách token.", file=sys.stderr)
    if not result.sources:
        print("Không có đoạn phù hợp với các điều kiện hiện tại. Chưa tạo ngữ cảnh.")
        return
    print(f"Số đoạn: {len(result.sources)} | Token đầu vào Qwen: {result.tokens}/{result.budget}")
    for i, hit in enumerate(result.sources, 1):
        print(f"[S{i}] Tệp {hit.id} | Đoạn {hit.ordinal} | Điểm {hit.score:.4f} | {visible(hit.path)}")
        print("   ", visible(hit.excerpt))
    if args.show_prompt:
        print("Chỉ dẫn hệ thống:", context.SYSTEM)
        print("Dữ liệu:", visible(result.prompt))
