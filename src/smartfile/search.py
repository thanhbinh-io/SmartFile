from dataclasses import dataclass
from pathlib import Path

from . import repository
from .paths import search_key
from .reader import text_key


@dataclass(frozen=True)
class SearchHit:
    id: int
    path: Path
    kind: str
    snippet: str | None
    read_error: bool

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


def find(query: str) -> list[SearchHit]:
    query = query.strip()
    if not query:
        raise ValueError("Nhập từ khóa cần tìm.")
    key = text_key(query)
    kinds = ("name", "path", "content")
    results = []
    for row, body in repository.matches(search_key(query), key):
        snippet = None
        if body is not None:
            snippet = _snippet(body, row["position"] - 1, len(key))
        results.append(SearchHit(
            row["id"], Path(row["path"]) / row["relative_path"],
            kinds[row["priority"]], snippet, row["read_state"] == "error"
        ))
    return results
