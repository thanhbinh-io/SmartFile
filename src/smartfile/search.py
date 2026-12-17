from dataclasses import dataclass
from pathlib import Path

from . import repository
from .paths import search_key


@dataclass(frozen=True)
class SearchHit:
    id: int
    path: Path
    by_name: bool


def find(query: str) -> list[SearchHit]:
    key = search_key(query.strip())
    if not key:
        raise ValueError("Nhập từ khóa cần tìm.")
    return [SearchHit(row["id"], Path(row["path"]) / row["relative_path"],
                      bool(row["by_name"])) for row in repository.matches(key)]
