"""Đọc phạm vi CLI hiện tại mà không đổi thư mục hay tạo chỉ mục."""
from dataclasses import dataclass
from pathlib import Path

from .. import repository, service, opener
from ..search import SearchHit

TYPES = {"Tất cả tệp": "", "PDF": "pdf", "Word": "docx", "Markdown": "md", "Văn bản": "txt"}
SORT = {"Liên quan": ("relevance", False), "Tên A–Z": ("name", False),
        "Mới sửa": ("modified", True), "Lớn nhất": ("size", True)}
LIMIT = 200


@dataclass(frozen=True)
class Page:
    root: Path
    hits: list[SearchHit]
    more: bool


def active():
    with repository.connect() as db:
        row = db.execute("SELECT path FROM roots WHERE active=1").fetchone()
    if row is None:
        raise ValueError("Chưa chọn thư mục. Hãy chạy lệnh scan trước.")
    return Path(row["path"])


def load(query="", kind="Tất cả tệp", order="Liên quan"):
    root = active()
    sort, desc = SORT[order]
    ext = TYPES[kind]
    opts = dict(sort=sort, desc=desc, limit=LIMIT + 1)
    if ext:
        opts["ext"] = [ext]
    elif not query.strip():
        opts["min_size"] = 0
    hits = service.find(query, **opts)
    if active() != root or any(not h.path.is_relative_to(root) for h in hits):
        raise ValueError("Phạm vi vừa thay đổi. Hãy tải lại.")
    return Page(root, hits[:LIMIT], len(hits) > LIMIT)


def launch(hit, folder=False):
    root, relative = repository.lookup(hit.id)
    if root / relative != hit.path:
        raise ValueError("Đường dẫn đã thay đổi. Hãy tải lại.")
    return opener.open_document(root, relative, folder=folder)


def size(n):
    if n is None:
        return "—"
    for unit in ("B", "KiB", "MiB", "GiB"):
        if n < 1024 or unit == "GiB":
            return f"{n} B" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
