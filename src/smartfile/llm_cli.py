"""Lệnh Qwen chạy cục bộ. Chỉ lệnh download có thể tải tệp."""
import sys
from .llm import local


def configure(commands):
    cmd = commands.add_parser("llm", help="Hỏi Qwen cục bộ, không tra cứu tài liệu")
    actions = cmd.add_subparsers(dest="action", required=True)
    actions.add_parser("status", help="Kiểm tra tệp Qwen cục bộ, không nạp trọng số")
    actions.add_parser("download", help="Tải Qwen nếu chưa có trong cache Notebook 01")
    for name, help_text in [("ask", "Hỏi một câu"), ("chat", "Hội thoại trong RAM, /exit để thoát")]:
        action = actions.add_parser(name, help=help_text)
        if name == "ask":
            action.add_argument("question", metavar="QUESTION")
        action.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
        action.add_argument("--max-new-tokens", type=int, default=128, help="Tối đa 1–512 token, mặc định 128")
        action.add_argument("--stats", action="store_true", help="In thiết bị, số token và thời gian sinh")


def _display(answer, model, stats):
    print("".join(c if c.isprintable() or c in "\n\t" else " " for c in answer.text))
    if answer.capped:
        print("Đã đạt giới hạn sinh. Có thể tăng --max-new-tokens.", file=sys.stderr)
    if stats:
        print(f"Thiết bị: {model.device} | Kiểu: {model.dtype} | Lượt trước: {answer.history_used}")
        print(f"Token vào: {answer.input_tokens} | Token sinh: {answer.output_tokens} | "
              f"Thời gian sinh: {answer.seconds:.3f} giây")


def _chat(model, args):
    history = []
    print("Qwen cục bộ | Không tra cứu tệp | /clear xóa lịch sử | /exit thoát")
    while True:
        question = input("Bạn > ").strip()
        if question == "/exit":
            return
        if question == "/clear":
            history.clear()
            print("Đã xóa lịch sử phiên.")
            continue
        if not question:
            continue
        try:
            answer = model.ask(question, history=history, max_new_tokens=args.max_new_tokens)
        except ValueError as exc:
            print(f"Lỗi: {exc}", file=sys.stderr)
            continue
        print("Qwen > ", end="")
        _display(answer, model, args.stats)
        history.append((question, answer.text))
        history = history[-min(local.HISTORY, answer.history_used + 1):]


def run(args):
    try:
        if args.action in ("status", "download"):
            folder = local.download() if args.action == "download" else local.cached()
            print("Mô hình:", local.MODEL_ID)
            if folder is None:
                print("Thiếu tệp Qwen. Chạy python scripts/smartfile_cli.py llm download")
            else:
                print("Đã tìm thấy Qwen:", folder)
            return
        local.validate(args.question if args.action == "ask" else "chat", args.max_new_tokens)
        model = local.LocalLLM(device=args.device)
        if args.action == "ask":
            answer = model.ask(args.question, max_new_tokens=args.max_new_tokens)
            _display(answer, model, args.stats)
        else:
            _chat(model, args)
    except ImportError as exc:
        raise RuntimeError(f"Kiểm tra môi trường Python của Notebook 01. {exc}") from exc
    except (KeyboardInterrupt, EOFError):
        print("\nĐã dừng Qwen.")
