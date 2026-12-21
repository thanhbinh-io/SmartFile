"""Tác vụ quản lý dùng chung chỉ mục, nhãn và vector với CLI."""

from dataclasses import dataclass
from pathlib import Path
import re

from .. import filters, service, tags, vector_store
from ..retrieval import semantic
from ..search import SearchHit
from . import library

MODES = ("Từ khóa", "Ngữ nghĩa", "Kết hợp")
FIELDS = {
    "tag": "Nhãn",
    "min_size": "Tối thiểu (1KB)",
    "max_size": "Tối đa (5MB)",
    "from_date": "Từ ngày",
    "to_date": "Đến ngày",
}


@dataclass(frozen=True)
class Results(library.Page):
    pending: int = 0


def options(kind, values):
    opts = {key: val.strip() for key, val in values.items() if val.strip()}
    if "tag" in opts:
        opts["tag"] = [opts["tag"]]
    if library.TYPES[kind]:
        opts["ext"] = [library.TYPES[kind]]
    filters.build(**opts)
    return opts


def search(query, kind, order, mode, values, device="auto", collection="files", pick_id=None):
    root = library.active()
    if pick_id is not None:
        from .. import repository

        with repository.connect() as db:
            row = db.execute("""SELECT f.* FROM files f JOIN roots r ON f.root_id=r.id
                                WHERE r.active=1 AND r.path=? AND f.id=?""",
                             (str(root), pick_id)).fetchone()
        if not row or row["relative_path"] != query:
            raise ValueError("Tệp đã đổi vị trí hoặc thư viện đã đổi. Hãy tải lại.")
        hit = SearchHit(pick_id, root / query, "name", None, row["read_state"] == "error",
                        row["size_bytes"], row["modified_ns"], row["read_state"] == "metadata")
        return Results(root, [hit], False)
    selected = None
    if collection in ("stars", "recent"):
        from .workspace import lists

        stars, recent = lists(root)
        selected = stars if collection == "stars" else recent
    opts = options(kind, values)
    sort, desc = library.SORT[order]
    pending = 0
    if mode == MODES[0] or not query.strip():
        if not query.strip() and not opts:
            opts["min_size"] = 0
        hits = service.find(
            query, sort=sort, desc=desc, limit=library.LIMIT + 1 if selected is None else None, **opts
        )
    else:
        # Lọc trước khi giới hạn số kết quả.
        if not opts:
            opts["min_size"] = 0
        allowed = {h.id: h for h in service.find("", sort=sort, desc=desc, **opts)}
        hits = []
        if allowed:
            result = semantic.find(
                query,
                device=device,
                hybrid=mode == MODES[2],
                top_k=2**63 - 1,
                ext=opts.get("ext", ()),
                tag=opts.get("tag", ()),
            )
            if result.root != root:
                raise ValueError("Đã đổi thư mục, hãy tải lại.")
            pending = result.pending
            ranked = {h.id: h for h in result.hits if h.id in allowed}
            for i in ranked if sort == "relevance" else allowed:
                if i not in ranked:
                    continue
                h, meta = ranked[i], allowed[i]
                if h.path != meta.path:
                    raise ValueError("Tệp vừa thay đổi, hãy tải lại.")
                hits.append(
                    SearchHit(
                        i,
                        h.path,
                        f"{h.score:.4f}",
                        " ".join(h.excerpt.split()),
                        False,
                        meta.size_bytes,
                        meta.modified_ns,
                    )
                )
                if selected is None and len(hits) > library.LIMIT:
                    break
    if selected is not None:
        hits = [h for h in hits if h.id in selected]
        if collection == "recent" and sort == "relevance" and not query.strip():
            hits.sort(key=lambda h: recent[h.id], reverse=True)
    if library.active() != root or any(not h.path.is_relative_to(root) for h in hits):
        raise ValueError("Phạm vi đã thay đổi, hãy tải lại.")
    return Results(root, hits[: library.LIMIT], len(hits) > library.LIMIT, pending)


def scan(folder):
    report = service.index(Path(folder))
    return (
        f"Đã quét {len(report.files)} tệp · Bỏ qua {report.skipped} · "
        f"Cảnh báo {len(report.notices)} · Lỗi {len(report.errors)}"
    )


def build(root, device="auto"):
    if library.active() != root:
        raise ValueError("Thư mục đã đổi. Hãy tải lại.")
    r = vector_store.build(device=device)
    return f"Đã cập nhật {r.updated} tệp · {r.encoded} vector mới · Dùng lại {r.reused}"


def details(hit):
    path, current, catalog = tags.inventory(hit.id)
    if path != hit.path:
        raise ValueError("Tệp đã đổi đường dẫn. Hãy tải lại.")
    return current, catalog


def change(hit, name, remove=False):
    details(hit)
    return tags.assign(hit.id, [name.strip()], remove=remove)[1]


def preview(text, query, limit=142):
    """Ưu tiên dòng có nhiều từ truy vấn, giữ nguyên đoạn đầy đủ ở Chi tiết."""
    if len(text) <= limit:
        return text
    words = set(re.findall(r"\w+", query.casefold()))
    spans = list(re.finditer(r"[^.!?\n]+[.!?]?", text))
    best = max(
        spans,
        key=lambda m: len(words.intersection(re.findall(r"\w+", m.group().casefold()))),
        default=None,
    )
    start = best.start() if best else 0
    if best and len(best.group()) > limit:
        pos = next(
            (m.start() for m in re.finditer(r"\w+", best.group()) if m.group().casefold() in words), 0
        )
        start += max(0, pos - limit // 3)
    start = min(start, len(text) - limit + 1)
    end = start + limit - int(start > 0)
    prefix = "…" if start else ""
    if end >= len(text):
        return prefix + text[start:].strip()
    return prefix + text[start : end - 1].strip() + "…"
