"""Xếp hạng đoạn trong kho E5 của thư mục đang chọn. Chỉ đọc SQLite."""
from dataclasses import dataclass
from math import fsum, isfinite, sqrt
from pathlib import Path
import re
import unicodedata

from .. import filters, repository, vector_store
from ..embeddings import e5


@dataclass(frozen=True)
class Hit:
    id: int
    path: Path
    ordinal: int
    excerpt: str
    cosine: float
    lexical: float
    score: float


@dataclass(frozen=True)
class Results:
    root: Path
    pending: int
    hits: list[Hit]


def _terms(text):
    return set(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold()))


def _query_vector(query, device):
    cache = Path(__file__).resolve().parents[3] / "models"
    try:
        encoder = e5.E5Encoder(e5.model_directory(cache, download=False), device)
        values = encoder.encode_query(query).tolist()
    except ImportError as exc:
        raise RuntimeError(f"Kiểm tra môi trường Python của Sprint 7. {exc}") from exc
    norm = sqrt(fsum(x*x for x in values))
    if len(values) != e5.DIMENSION or not isfinite(norm) or norm == 0:
        raise ValueError("Vector truy vấn không hợp lệ.")
    return [x / norm for x in values]


def find(query, *, top_k=5, hybrid=False, ext=(), tag=(), device="auto", min_score=None):
    if not isinstance(top_k, int) or top_k < 1:
        raise ValueError("--top-k phải là số nguyên dương.")
    result = ranked(query, hybrid=hybrid, ext=ext, tag=tag, device=device,
                    min_score=min_score, one_per_file=True)
    return Results(result.root, result.pending, result.hits[:top_k])


def ranked(query, *, hybrid=False, ext=(), tag=(), device="auto", min_score=None,
           one_per_file=False):
    """Cho phép RAG lấy nhiều đoạn mà vẫn giữ hành vi cũ của lệnh semantic."""
    query = query.strip()
    if not query:
        raise ValueError("Hãy nhập câu hỏi hoặc từ khóa.")
    if min_score is not None and not -1 <= min_score <= 1:
        raise ValueError("--min-score phải nằm trong khoảng từ -1 đến 1.")
    selection = filters.build(ext=ext, tag=tag)
    root, _, pending, count = vector_store.status()
    if not count:
        if pending:
            raise ValueError("Chưa có đoạn hợp lệ. Chạy python scripts/smartfile_cli.py vector build")
        raise ValueError("Không có văn bản để tìm. Hãy scan thư mục có tài liệu đọc được rồi chạy vector build.")

    allowed = None
    if selection.constrained:
        allowed = {row["id"] for row, _ in repository.matches("", "", selection)}
        if not allowed:
            return Results(root, pending, [])

    # Tải mô hình trước khi mở giao dịch đọc để không chặn watch lúc khởi tạo.
    vector = _query_vector(query, device)
    words = _terms(query) if hybrid else set()
    best = {}
    for file_id, path, ordinal, _, text, values in vector_store.passages():
        if allowed is not None and file_id not in allowed:
            continue
        dot = fsum(x * y for x, y in zip(vector, values, strict=True))
        norm = sqrt(fsum(y*y for y in values))
        cosine = max(-1., min(1., dot / norm))
        lexical = 0.
        if words:
            lexical = len(words & _terms(path.name + " " + text)) / len(words)
        score = 0.8 * cosine + 0.2 * lexical if words else cosine
        if min_score is not None and score < min_score:
            continue
        key = file_id if one_per_file else (file_id, ordinal)
        old = best.get(key)
        if old is None or (score, cosine) > (old.score, old.cosine):
            best[key] = Hit(file_id, path, ordinal, text, cosine, lexical, score)

    if vector_store.status()[0] != root:
        raise RuntimeError("Thư mục đang chọn đã đổi. Hãy tìm lại.")
    hits = sorted(best.values(), key=lambda h: (-h.score, -h.cosine, str(h.path).casefold(), h.id, h.ordinal))
    return Results(root, pending, hits)
