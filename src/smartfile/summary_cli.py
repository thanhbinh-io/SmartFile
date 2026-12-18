"""Lệnh tóm tắt bằng mã tệp, chỉ xuất ra terminal."""
import sys
from .llm.summary import summarize


def configure(commands):
    cmd = commands.add_parser("summarize", help="Tóm tắt tài liệu đã quét theo mã tệp")
    cmd.add_argument("id", type=int, metavar="ID", help="Mã từ search hoặc semantic")
    cmd.add_argument("--rewrite", action="store_true", help="Hiện thêm bản nháp diễn đạt lại bằng Qwen")
    cmd.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    cmd.add_argument("--stats", action="store_true", help="Hiện số lần sinh và tổng thời gian sinh")


def visible(text):
    return "".join(c if c.isprintable() else " " for c in str(text))


def run(args):
    try:
        result = summarize(args.id, device=args.device, rewrite=args.rewrite)
    except KeyboardInterrupt:
        print("Đã dừng tóm tắt.", file=sys.stderr)
        return
    print(f"[{args.id}] {visible(result.document.path)}")
    if result.document.notice:
        print("Lưu ý:", visible(result.document.notice), file=sys.stderr)
    print("Tóm tắt trích nguyên văn")
    for i, text in result.excerpts:
        print(f"  [Đoạn {i}] {visible(text)}")
    if result.draft:
        print("Bản nháp Qwen · Cần đối chiếu với bản gốc")
        print(visible(result.draft))
    if any(a.capped for a in result.calls):
        print("Có lượt đạt giới hạn 96 token. Bản nháp có thể thiếu ý.", file=sys.stderr)
    if args.stats:
        elapsed = sum(a.seconds for a in result.calls)
        print(f"Thiết bị: {result.device} | Vòng xử lý: {result.passes} | "
              f"Lượt sinh: {len(result.calls)} | Thời gian sinh: {elapsed:.3f} giây")
