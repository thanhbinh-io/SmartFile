"""Đường dẫn thật dùng để mở tệp. Khóa Unicode chỉ dùng để tìm."""
import os
from pathlib import Path
import stat
import unicodedata


def state_dir() -> Path:
    base = os.getenv("LOCALAPPDATA") or Path.home() / ".local" / "share"
    return (Path(base) / "SmartFile").resolve()


def search_key(value: str) -> str:
    return unicodedata.normalize("NFC", value.replace("\\", "/").casefold())


def is_link(info: os.stat_result) -> bool:
    # Loại cả junction và các reparse point khác trên Windows.
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def checked_root(value: Path) -> Path:
    path = Path(value).expanduser()
    if is_link(path.lstat()):
        raise ValueError("Hãy chọn thư mục thật thay cho liên kết.")
    root = path.resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    if root.is_relative_to(state_dir()):
        raise ValueError("Thư mục dữ liệu của SmartFile nằm ngoài phạm vi quét.")
    return root


def checked_file(root: Path, relative: str) -> Path:
    if checked_root(root) != root:
        raise ValueError("Thư mục gốc đã thay đổi. Hãy quét lại.")
    rel = Path(relative)
    if rel.anchor or ".." in rel.parts or not rel.parts:
        raise ValueError("Đường dẫn không hợp lệ.")
    path = root
    for part in rel.parts:
        path = path / part
        if is_link(path.lstat()):
            raise ValueError("Đường dẫn chứa liên kết. Hãy quét lại.")
    target = path.resolve(strict=True)
    if (not target.is_relative_to(root) or target.is_relative_to(state_dir())
            or not target.is_file()):
        raise ValueError("Tệp không còn trong phạm vi. Hãy quét lại.")
    return target
