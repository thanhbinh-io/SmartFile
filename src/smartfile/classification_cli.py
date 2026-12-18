"""Xem trước đề xuất, chọn từng nhãn rồi xác nhận trước khi ghi."""
import re
import sys
from .llm import classification


def configure(commands):
    cmd = commands.add_parser("classify", help="Phân loại tài liệu và gợi ý nhãn theo nội dung")
    cmd.add_argument("id", type=int, metavar="ID", help="Mã tệp từ search hoặc semantic")
    cmd.add_argument("--apply", action="store_true", help="Chọn nhãn và xác nhận trước khi gắn")
    cmd.add_argument("--rules-only", action="store_true", help="Chạy bằng quy tắc, không nạp Qwen")
    cmd.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    cmd.add_argument("--stats", action="store_true", help="Hiện thiết bị và thời gian sinh từ khóa")


def _visible(text):
    return "".join(c if c.isprintable() else " " for c in str(text))


def _choose(result):
    raw = input("Chọn số nhãn (ví dụ 1,3), * chọn tất cả, Enter hủy > ").strip()
    if not raw:
        return []
    if raw == "*":
        indexes = list(range(1, len(result.suggestions) + 1))
    else:
        if not re.fullmatch(r"[1-6](?:\s*,\s*[1-6])*", raw):
            raise ValueError("Nhập số thứ tự cách nhau bằng dấu phẩy. Chưa ghi nhãn.")
        indexes = list(dict.fromkeys(int(n) for n in raw.split(",")))
        if max(indexes) > len(result.suggestions):
            raise ValueError("Số nhãn ngoài danh sách. Chưa ghi nhãn.")
    labels = " | ".join(result.suggestions[i-1].name for i in indexes)
    print("Đã chọn:", _visible(labels))
    confirm = input("Gắn các nhãn đã chọn? [y/N] ").strip().casefold()
    return indexes if confirm in {"y", "yes", "có"} else []


def run(args):
    try:
        result = classification.analyze(args.id, device=args.device, rules_only=args.rules_only)
        print(f"[{args.id}] {_visible(result.document.path)}")
        if result.document.notice:
            print("Lưu ý:", _visible(result.document.notice), file=sys.stderr)
        print("Loại đề xuất:", result.category)
        if result.category_evidence:
            print("Cụm từ nhận diện:", _visible(result.category_evidence))
        print("Từ khóa:", _visible(" | ".join(result.keywords)) or "(không có)")
        print("Đã gắn:", _visible(" | ".join(result.assigned)) or "(chưa có)")
        if result.sampled:
            print("Qwen đọc mẫu đầu, giữa và cuối. Đã đối chiếu từ khóa với toàn văn.")
        if args.stats:
            print(f"Chế độ: {result.device} | Thời gian sinh: {result.seconds:.3f} giây")
        if not result.suggestions:
            print("Không có nhãn cần bổ sung.")
            return
        print("Nhãn đề xuất")
        for i, item in enumerate(result.suggestions, 1):
            where = "dùng lại" if item.existing else "mới"
            print(f"  {i}. {_visible(item.name)} [{where}]")
            print("     ", _visible(item.evidence))
        if not args.apply:
            print("Chỉ xem trước. Thêm --apply để chọn nhãn và xác nhận.")
            return
        indexes = _choose(result)
    except (EOFError, KeyboardInterrupt):
        print("\nĐã hủy. Chưa ghi nhãn.")
        return
    if not indexes:
        print("Đã hủy. Chưa ghi nhãn.")
        return
    _, labels = classification.apply(result, indexes)
    print("Nhãn sau khi lưu:", _visible(" | ".join(labels)))
