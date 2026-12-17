"""Kiểm tra tham số trước khi truy vấn SQLite."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
import re
import unicodedata


def parse_size(value: str) -> int:
    match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)\s*([KMGT]?I?B)?", value.strip().upper())
    units = {"B": 1, "KB": 1000, "MB": 1000**2, "GB": 1000**3, "TB": 1000**4,
             "KIB": 1024, "MIB": 1024**2, "GIB": 1024**3, "TIB": 1024**4}
    if not match or (match[2] or "B") not in units:
        raise ValueError("Dung lượng không hợp lệ. Ví dụ: 512, 25KB, 1.5MiB.")
    size = Decimal(match[1]) * units[match[2] or "B"]
    if size != int(size) or size > 2**63 - 1:
        raise ValueError("Dung lượng phải quy đổi được thành số byte nguyên hợp lệ.")
    return int(size)


def _midnight(value: str, *, next_day=False) -> int:
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError
        day = date.fromisoformat(value) + timedelta(days=int(next_day))
        ns = int(datetime.combine(day, time.min).timestamp()) * 1_000_000_000
        if not -(2**63) <= ns < 2**63:
            raise ValueError
        return ns
    except (OSError, OverflowError, ValueError) as exc:
        raise ValueError("Ngày không hợp lệ. Dùng YYYY-MM-DD theo giờ máy.") from exc


def _extension(value: str) -> str:
    ext = unicodedata.normalize("NFC", value.strip().removeprefix(".").casefold())
    if not ext or not ext.isprintable() or any(c in ext for c in "./\\*? "):
        raise ValueError("Dùng đuôi tệp riêng lẻ, ví dụ --ext pdf --ext docx.")
    return "." + ext


@dataclass(frozen=True)
class Filters:
    extensions: tuple[str, ...] = ()
    tag_keys: tuple[str, ...] = ()
    min_bytes: int | None = None
    max_bytes: int | None = None
    start_ns: int | None = None
    stop_ns: int | None = None
    sort: str = "relevance"
    desc: bool = False
    limit: int | None = None

    @property
    def constrained(self):
        return bool(self.extensions or self.tag_keys) or any(x is not None for x in
            (self.min_bytes, self.max_bytes, self.start_ns, self.stop_ns))


def build(*, ext=(), tag=(), min_size=None, max_size=None, from_date=None,
          to_date=None, sort="relevance", desc=False, limit=None):
    from .tags import label_keys
    low = parse_size(str(min_size)) if min_size is not None else None
    high = parse_size(str(max_size)) if max_size is not None else None
    start = _midnight(from_date) if from_date is not None else None
    stop = _midnight(to_date, next_day=True) if to_date is not None else None
    if low is not None and high is not None and low > high:
        raise ValueError("--min-size phải nhỏ hơn hoặc bằng --max-size.")
    if start is not None and stop is not None and start >= stop:
        raise ValueError("--from-date phải trước hoặc trùng --to-date.")
    if limit is not None and not 1 <= limit < 2**63:
        raise ValueError("--limit phải là số nguyên dương hợp lệ.")
    if sort not in ("relevance", "name", "size", "modified"):
        raise ValueError("Thứ tự sắp xếp không hợp lệ.")
    if isinstance(ext, str):
        ext = (ext,)
    if isinstance(tag, str):
        tag = (tag,)
    return Filters(tuple(sorted({_extension(x) for x in ext})), tuple(label_keys(tag)),
                   low, high, start, stop, sort, desc, limit)
