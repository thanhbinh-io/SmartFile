"""Đọc tài liệu UTF-8 theo từng tệp. Không sửa bản gốc."""
from dataclasses import dataclass
import os
from pathlib import Path
import unicodedata

from .paths import checked_file
from .scanner import FileInfo

SUPPORTED = {".txt", ".md"}


@dataclass(frozen=True)
class Content:
    state: str
    body: str | None = None
    key: str | None = None


def text_key(text: str) -> str:
    # Dấu gạch chéo trong nội dung là ký tự thật, khác với đường dẫn.
    return unicodedata.normalize("NFC", text).casefold()


def read_content(root: Path, item: FileInfo) -> Content:
    if Path(item.relative).suffix.lower() not in SUPPORTED:
        return Content("metadata")
    path = checked_file(root, item.relative)
    with path.open("r", encoding="utf-8-sig") as stream:
        info = os.fstat(stream.fileno())
        if (info.st_size, info.st_mtime_ns) != (item.size, item.modified_ns):
            raise OSError("Tệp đã thay đổi trước khi đọc. Hãy quét lại.")
        text = stream.read()
        after = os.fstat(stream.fileno())
    if (after.st_size, after.st_mtime_ns) != (item.size, item.modified_ns):
        raise OSError("Tệp đã thay đổi trong lúc đọc. Hãy quét lại.")
    if "\x00" in text:
        raise ValueError("Nội dung có ký tự NUL. Kiểm tra định dạng UTF-8.")
    body = unicodedata.normalize("NFC", text)
    return Content("ready", body, text_key(body))
