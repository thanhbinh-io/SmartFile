"""Đọc TXT, Markdown, PDF và DOCX theo từng tệp. Không sửa bản gốc."""
from dataclasses import dataclass
import os
from pathlib import Path
import unicodedata

from .documents import extract, MetadataOnly
from .paths import checked_file
from .scanner import FileInfo

SUPPORTED = {".txt", ".md", ".pdf", ".docx"}


@dataclass(frozen=True)
class Content:
    state: str
    body: str | None = None
    key: str | None = None
    notice: str | None = None


def text_key(text: str) -> str:
    # Dấu gạch chéo trong nội dung là ký tự thật, khác với đường dẫn.
    return unicodedata.normalize("NFC", text).casefold()


def read_content(root: Path, item: FileInfo) -> Content:
    name = Path(item.relative)
    suffix = name.suffix.lower()
    path = checked_file(root, item.relative)
    if suffix not in SUPPORTED or (suffix == ".docx" and name.name.startswith("~$")):
        return Content("metadata")
    if item.size > 64 * 1024**2:
        raise MetadataOnly("Tệp vượt 64 MiB. Chỉ lập chỉ mục tên và đường dẫn.")
    notice = None
    binary = suffix in {".pdf", ".docx"}
    with path.open("rb" if binary else "r", encoding=None if binary else "utf-8-sig") as stream:
        info = os.fstat(stream.fileno())
        if (info.st_size, info.st_mtime_ns) != (item.size, item.modified_ns):
            raise OSError("Tệp đã thay đổi trước khi đọc. Hãy quét lại.")
        if binary:
            text, notice = extract(stream, suffix)
        else:
            text = stream.read()
        after = os.fstat(stream.fileno())
    if (after.st_size, after.st_mtime_ns) != (item.size, item.modified_ns):
        raise OSError("Tệp đã thay đổi trong lúc đọc. Hãy quét lại.")
    if "\x00" in text:
        raise ValueError("Nội dung có ký tự NUL. Kiểm tra định dạng UTF-8.")
    body = unicodedata.normalize("NFC", text)
    return Content("ready", body, text_key(body), notice)
