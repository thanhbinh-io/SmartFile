import os
from pathlib import Path

from .paths import checked_file

DOCUMENTS = {".txt", ".md", ".pdf", ".docx", ".xlsx", ".pptx", ".csv"}


def launch(path: Path) -> None:
    if os.name != "nt":
        raise OSError("Chức năng mở tệp yêu cầu Windows.")
    os.startfile(str(path))


def open_document(root: Path, relative: str, *, folder: bool) -> str:
    path = checked_file(root, relative)
    if folder or path.suffix.lower() not in DOCUMENTS:
        launch(path.parent)
        reason = "" if folder else "Loại tệp chưa hỗ trợ mở trực tiếp. "
        return f"{reason}Đã yêu cầu mở thư mục {path.parent}"
    launch(path)
    return f"Đã yêu cầu mở {path}"
