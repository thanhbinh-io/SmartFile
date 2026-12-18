"""Tìm đoạn liên quan và trả về mã tệp dùng với lệnh open."""
import sys

from .retrieval.semantic import find


def configure(commands):
    cmd = commands.add_parser("semantic", help="Tìm theo nghĩa trong kho vector cục bộ")
    cmd.add_argument("query", metavar="QUERY", help="Câu hỏi hoặc từ khóa")
    cmd.add_argument("--top-k", "--limit", type=int, default=5, help="Số tệp tối đa, mặc định 5")
    cmd.add_argument("--hybrid", action="store_true", help="Kết hợp điểm cosine và độ khớp từ khóa")
    cmd.add_argument("--min-score", type=float, help="Điểm xếp hạng tối thiểu từ -1 đến 1")
    cmd.add_argument("--ext", action="append", default=[], help="Lặp để chọn nhiều đuôi tệp (HOẶC)")
    cmd.add_argument("--tag", action="append", default=[], help="Lặp để yêu cầu đủ các nhãn (VÀ)")
    cmd.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")


def _visible(text):
    return "".join(ch if ch.isprintable() else " " for ch in str(text))


def run(args):
    result = find(args.query, top_k=args.top_k, hybrid=args.hybrid, min_score=args.min_score,
                  ext=args.ext, tag=args.tag, device=args.device)
    print("Thư mục:", _visible(result.root))
    if result.pending:
        print(f"Lưu ý: {result.pending} tệp chưa có vector mới. Chạy vector build để cập nhật.",
              file=sys.stderr)
    print(f"Kết quả: {len(result.hits)}")
    for hit in result.hits:
        scores = f"Cosine: {hit.cosine:.4f}"
        if args.hybrid:
            scores = f"Kết hợp: {hit.score:.4f} | {scores} | Khớp từ: {hit.lexical:.4f}"
        print(f"[{hit.id}] {scores} | Đoạn {hit.ordinal} | {_visible(hit.path)}")
        print("   ", _visible(hit.excerpt))
