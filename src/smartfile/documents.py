"""Trích xuất văn bản từ PDF và DOCX cục bộ. Không thực thi macro hoặc gọi OCR."""
from typing import BinaryIO, Iterator
from zipfile import ZipFile


class MetadataOnly(ValueError):
    """Vẫn lập chỉ mục tên và đường dẫn, kèm thông báo cho người dùng."""


def _pdf(stream: BinaryIO) -> tuple[str, str | None]:
    from pypdf import PdfReader

    if b"%PDF-" not in stream.read(1024):
        raise MetadataOnly("Tệp thiếu chữ ký PDF. Chỉ lập chỉ mục tên và đường dẫn.")
    stream.seek(0)
    pdf = PdfReader(stream)
    if pdf.is_encrypted:
        raise MetadataOnly("PDF được mã hóa. Chỉ lập chỉ mục tên và đường dẫn.")
    parts = []
    empty = 0
    for page in pdf.pages:
        text = "\n".join(" ".join(line.split()) for line in
                         (page.extract_text() or "").splitlines() if line.strip())
        if text:
            parts.append(text)
        else:
            empty += 1
    if not parts:
        raise MetadataOnly("PDF không có chữ trích xuất được. Chưa hỗ trợ OCR.")
    warning = f"{empty} trang không có chữ trích xuất được." if empty else None
    return "\n".join(parts), warning


def _blocks(container) -> Iterator[str]:
    from docx.text.paragraph import Paragraph

    for block in container.iter_inner_content():
        if isinstance(block, Paragraph):
            text = " ".join(block.text.split())
            if text:
                yield text
        else:
            # Duyệt cả bảng lồng nhau. Ô gộp có thể xuất hiện nhiều lần.
            seen = set()
            for row in block.rows:
                for cell in row.cells:
                    if cell._tc not in seen:
                        seen.add(cell._tc)
                        yield from _blocks(cell)


def _docx(stream: BinaryIO) -> tuple[str, None]:
    from docx import Document

    with ZipFile(stream) as archive:
        if sum(info.file_size for info in archive.infolist()) > 128 * 1024**2:
            raise MetadataOnly("DOCX vượt 128 MiB sau giải nén. Chỉ lập chỉ mục tên và đường dẫn.")
    stream.seek(0)
    text = "\n".join(_blocks(Document(stream)))
    if not text:
        raise MetadataOnly("DOCX không có văn bản trong đoạn hoặc bảng. Chưa hỗ trợ OCR.")
    return text, None


def extract(stream: BinaryIO, suffix: str) -> tuple[str, str | None]:
    try:
        if suffix == ".pdf":
            return _pdf(stream)
        if suffix == ".docx":
            return _docx(stream)
        raise MetadataOnly("Định dạng chưa hỗ trợ.")
    except MetadataOnly:
        raise
    except ImportError as exc:
        raise MetadataOnly(
            "Thiếu thư viện. Chạy python -m pip install -r requirements-documents.txt rồi quét lại."
        ) from exc
    except (PermissionError, FileNotFoundError, MemoryError):
        raise
    except Exception as exc:
        # Thư viện có thể phát sinh nhiều loại ngoại lệ với tệp sai định dạng.
        # Không ghi nội dung tài liệu vào thông báo.
        raise MetadataOnly(
            f"Không trích xuất được {suffix} ({type(exc).__name__}). Chỉ lập chỉ mục tên và đường dẫn."
        ) from exc
