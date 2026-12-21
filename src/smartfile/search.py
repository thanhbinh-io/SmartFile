from dataclasses import dataclass
from pathlib import Path

from . import filters, repository
from .paths import search_key
from .reader import text_key


@dataclass(frozen=True)
class SearchHit:
    id: int
    path: Path
    kind: str
    snippet: str | None
    read_error: bool
    size_bytes: int | None = None
    modified_ns: int | None = None
    metadata_only: bool = False

    @property
    def by_name(self) -> bool:
        return self.kind == "name"


def _snippet(body: str, offset: int, length: int, radius: int = 52) -> str:
    # casefold có thể đổi độ dài, ví dụ ß thành ss. Ánh xạ về văn bản NFC.
    start = end = 0
    folded = 0
    for i, char in enumerate(body):
        if folded <= offset:
            start = i
        folded += len(char.casefold())
        if folded >= offset + length:
            end = i + 1
            break
    left, right = max(0, start - radius), min(len(body), end + radius)
    visible = "".join(c if c.isprintable() else " " for c in body[left:right])
    return ("…" if left else "") + visible.strip() + ("…" if right < len(body) else "")


def find(query: str = "", **options) -> list[SearchHit]:
    selection = filters.build(**options)
    query = query.strip()
    if not query and not selection.constrained:
        raise ValueError("Nhập từ khóa hoặc chọn ít nhất một bộ lọc.")
    key = text_key(query)
    kinds = ("name", "path", "content", "filter")
    results = []
    for row, body in repository.matches(search_key(query), key, selection):
        snippet = None
        if body is not None:
            snippet = _snippet(body, row["position"] - 1, len(key))
        results.append(SearchHit(
            row["id"], Path(row["path"]) / row["relative_path"],
            kinds[row["priority"]], snippet, row["read_state"] == "error",
            row["size_bytes"], row["modified_ns"], row["read_state"] == "metadata"
        ))
    return results
