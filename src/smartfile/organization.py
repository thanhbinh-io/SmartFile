"""Đề xuất tên và thư mục. Không di chuyển, tạo hoặc đổi tên tệp."""
from dataclasses import dataclass
from math import fsum
import re
import unicodedata

from . import folders, repository, tags
from .embeddings import e5
from .llm import classification, summary, local


@dataclass(frozen=True)
class Choice:
    path: str
    score: float
    reason: str
    warning: str


@dataclass(frozen=True)
class Preview:
    filename: str
    evidence: str
    choices: tuple[Choice, ...]
    engine: str
    skipped: int
    keywords: tuple[str, ...]


def plain(value):
    return " ".join(unicodedata.normalize("NFC", value).split())


def words(value):
    return re.findall(r"[^\W_]+", plain(value).casefold())


def filename(analysis):
    source = analysis.document
    body = plain(source.body)
    title = analysis.category_evidence or ""
    if title:
        # Chỉ dùng tuần hoặc chủ đề đứng liền sau dấu hiệu loại tài liệu.
        pos = body.casefold().find(title.casefold())
        tail = body[pos + len(title):] if pos >= 0 else ""
        week = re.match(r"\s+(tuần|week)\s+([0-9]{1,3})\b", tail, re.I)
        if week:
            title += f" {week[1]} {int(week[2]):02d}"
        else:
            for term in sorted(analysis.keywords, key=len, reverse=True):
                if re.match(re.escape(term) + r"(?!\w)", tail.lstrip(), re.I):
                    title += " " + term
                    break
    if not title:
        title = next((term for term in analysis.keywords if term.casefold() in body.casefold()), "")
    if not title:
        return source.path.name, "Thiếu cụm từ nhận diện, giữ tên hiện tại."
    ascii_title = unicodedata.normalize("NFD", title.casefold().replace("đ", "d"))
    stem = "_".join(re.findall("[a-z0-9]+", ascii_title.encode("ascii", "ignore").decode()))
    if not stem:
        return source.path.name, "Giữ tên hiện tại vì chưa có tên phù hợp."
    name = stem[:90].rstrip("_").capitalize() + source.path.suffix
    try:
        folders.normalize(name)
    except ValueError:
        name = "Tai_lieu_" + name
    return name, title


def destinations(root, items):
    plan = folders.preview(root, items)
    parents = {p.rsplit("/", 1)[0] for p in items if "/" in p}
    available = [p for p in plan.paths if p not in parents or items[p].strip()]
    valid = [p for p in available if p not in plan.blocked and p not in plan.missing]
    if not valid:
        raise ValueError("Chưa có thư mục đích hợp lệ. Mở Cấu trúc lưu trữ, lưu và tạo thư mục trước.")
    return valid, len(available) - len(valid)


def short(text):
    # Giới hạn cả khi văn bản chứa ký tự tốn nhiều token.
    return text.encode("utf8")[:450].decode("utf8", "ignore")


def similarities(analysis, paths, items, device):
    encoder = e5.E5Encoder(e5.model_directory(local.CACHE), device=device)
    query = short(" ".join([analysis.category_evidence or "", *analysis.keywords,
                            plain(analysis.document.body)[:600]]))
    vector = encoder.encode_query(query).tolist()
    passages = [short(f"{p.split('/')[-1]} · {items[p]} · {p}") for p in paths]
    embeddings = encoder.encode_passages(passages).tolist()
    return [fsum(x*y for x, y in zip(vector, v, strict=True)) for v in embeddings]


def rank(analysis, paths, items, scores):
    body = set(words(analysis.document.body))
    category = set(words(analysis.category_evidence or ""))
    tokens = set(words(" ".join((*analysis.keywords, *analysis.assigned))))
    sequence = words(analysis.document.body)
    phrases = set(zip(sequence, sequence[1:]))
    for name in (*analysis.keywords, *analysis.assigned):
        parts = words(name)
        phrases.update(zip(parts, parts[1:]))
    ranked = []
    for path, cosine in zip(paths, scores, strict=True):
        title = list(dict.fromkeys(words(path.split("/")[-1])))
        desc = words(items[path])
        pairs = set(zip(desc, desc[1:])) - {("tài", "liệu")}
        overlaps = {" ".join(pair) for pair in pairs & phrases}
        overlaps.update(w for w in desc if w in (body | tokens) and
                        (len(desc) == 1 or (w.isascii() and len(w) > 1)))
        matched = [w for w in title if w in body or w in tokens]
        name_score = len(matched) / max(1, len(title))
        note_score = min(1., len(overlaps) / max(1, len(pairs)))
        category_match = bool(category and category.issubset(title))
        lexical = .55*name_score + .20*note_score + .25*category_match
        score = lexical if cosine is None else .55*cosine + .45*lexical
        clues = []
        if category_match:
            clues.append("Loại " + analysis.category)
        if matched:
            clues.append("Khớp tên thư mục: " + ", ".join(matched))
        if note_score:
            clues.append("Khớp mô tả: " + ", ".join(sorted(overlaps)[:3]))
        if not clues:
            clues.append("Ít bằng chứng từ khóa, cần kiểm tra thêm")
        if cosine is not None:
            clues.append(f"Cosine {cosine:.3f}")
        if cosine is not None or lexical > 0:
            ranked.append((path, score, " · ".join(clues)))
    return sorted(ranked, key=lambda row: (-row[1], row[0].casefold()))[:3]


def warning(root, path, filename, source):
    if folders.inspect(root, path) != "exists":
        raise ValueError("Thư mục đích đã thay đổi. Hãy thử lại.")
    target = root / path / filename
    if target == source:
        return "Đã ở đúng vị trí và tên này."
    try:
        target.lstat()
    except FileNotFoundError:
        return "Đang ở thư mục này." if target.parent == source.parent else ""
    return "Trùng tên tại đích. Không ghi đè."


def suggest(hit, root, rules_only=False, device="auto"):
    if not hit or not root:
        raise ValueError("Chọn một tài liệu đã quét trước khi mở trợ lý.")
    active, rel = repository.lookup(hit.id)
    if active != root or active / rel != hit.path:
        raise ValueError("Tài liệu hoặc thư viện đã đổi. Hãy tải lại.")
    items = folders.load(root)
    paths, skipped = destinations(root, items)
    info = classification.analyze(hit.id, device=device, rules_only=rules_only)
    if info.document.path != hit.path:
        raise ValueError("Đường dẫn đã thay đổi.")
    name, evidence = filename(info)
    scores = [None]*len(paths) if rules_only else similarities(info, paths, items, device)
    ranked = rank(info, paths, items, scores)
    if (summary.source(hit.id) != info.document or folders.load(root) != items or
            tags.inventory(hit.id) != (hit.path, info.assigned, info.catalog)):
        raise ValueError("Tài liệu, nhãn hoặc cấu trúc đã thay đổi. Hãy thử lại.")
    choices = tuple(Choice(p, score, why, warning(root, p, name, hit.path))
                    for p, score, why in ranked)
    engine = "Quy tắc" if rules_only else f"Qwen + E5 · {info.device}"
    return Preview(name, evidence, choices, engine, skipped, tuple(info.keywords))
