"""Xem ngữ cảnh hoặc hỏi đáp cục bộ có dẫn nguồn."""
import sys
from time import perf_counter

from .rag import answer, context


def configure(commands):
    rag = commands.add_parser("rag", help="Truy hồi ngữ cảnh và hỏi đáp có nguồn")
    actions = rag.add_subparsers(dest="action", required=True)
    evaluate = actions.add_parser("evaluate", help="Đánh giá RAG với bộ mẫu Sprint 4")
    evaluate.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    evaluate.add_argument("--top-k", type=int, choices=(1, 2), default=2)
    evaluate.add_argument("--csv", metavar="FILE", help="Lưu CSV mới, mặc định chỉ in kết quả")
    cmd = actions.add_parser("context", help="Xem đoạn trích và đo số token đầu vào cho Qwen")
    _options(cmd)
    ask = actions.add_parser("ask", help="Hỏi đáp bằng Qwen và đối chiếu nguồn")
    _options(ask)
    ask.add_argument("--max-new-tokens", type=int, default=128, help="Giới hạn sinh 1–512, mặc định 128")
    ask.add_argument("--stats", action="store_true", help="Xem thời gian xử lý và số token")


def _options(cmd):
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
    cmd.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto", help="Thiết bị chạy mô hình")
    cmd.add_argument("--show-prompt", action="store_true", help="Xem chỉ dẫn và dữ liệu đầu vào")


def visible(value):
    return "".join(c if c.isprintable() else " " for c in str(value))


def run(args):
    if args.action == "evaluate":
        from .rag import evaluation
        evaluation.run(device=args.device, top_k=args.top_k, csv_file=args.csv)
        return
    asking = args.action == "ask"
    if asking:
        answer.validate(args.question, args.max_new_tokens)
    start = perf_counter()
    result = context.build(args.question, top_k=args.top_k, per_file=args.per_file,
                           budget=args.budget, hybrid=args.hybrid, min_score=args.min_score,
                           ext=args.ext, tag=args.tag, device=args.device)
    elapsed = perf_counter() - start
    print("Thư mục:", visible(result.root))
    if result.pending:
        print(f"Có {result.pending} tệp cần cập nhật. Chạy vector build.", file=sys.stderr)
    if result.skipped_stale:
        print(f"Bỏ qua {result.skipped_stale} đoạn không xác minh được. Chạy scan rồi vector build.",
              file=sys.stderr)
    if result.skipped_size:
        print(f"Bỏ qua {result.skipped_size} đoạn vượt ngân sách token.", file=sys.stderr)
    if asking:
        reply = answer.respond(result, device=args.device, max_new_tokens=args.max_new_tokens,
                               tag=args.tag, ext=args.ext)
        print(reply.mode)
        print(visible(reply.text))
        if reply.refs:
            print("Nguồn đối chiếu")
            for i in reply.refs:
                _source(i, result.sources[i - 1])
        if args.stats:
            print(f"Truy hồi và chuẩn bị: {elapsed:.3f} giây | Số đoạn: {len(result.sources)}")
            if reply.device:
                print(f"Qwen: {reply.device} | Nạp: {reply.load_seconds:.3f} giây | "
                      f"Sinh: {reply.seconds:.3f} giây")
                print(f"Token vào: {result.tokens}/{result.budget} | Token sinh: {reply.output_tokens}")
            else:
                print("Không chạy Qwen.")
        if args.show_prompt and result.sources:
            _prompt(result)
        return
    if not result.sources:
        print("Không có đoạn phù hợp với các điều kiện hiện tại. Chưa tạo ngữ cảnh.")
        return
    print(f"Số đoạn: {len(result.sources)} | Token đầu vào Qwen: {result.tokens}/{result.budget}")
    for i, hit in enumerate(result.sources, 1):
        _source(i, hit)
    if args.show_prompt:
        _prompt(result)


def _source(i, hit):
    print(f"[S{i}] Tệp {hit.id} | Đoạn {hit.ordinal} | Điểm {hit.score:.4f} | {visible(hit.path)}")
    print("   ", visible(hit.excerpt))


def _prompt(result):
    print("Chỉ dẫn hệ thống:", context.SYSTEM)
    print("Dữ liệu:", visible(result.prompt))
