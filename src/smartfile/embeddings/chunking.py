"""Chia văn bản NFC đã lưu, giữ vị trí ký tự trong files.body."""
from dataclasses import dataclass
from hashlib import sha256
import re

from .e5 import prepare

TOKEN_LIMIT = 256
CHAR_LIMIT = 1200
OVERLAP = 100
PARAGRAPH = re.compile(r"\n[ \t]*\n(?:[ \t]*\n)*")


@dataclass(frozen=True)
class Chunk:
    start: int
    end: int
    tokens: int
    digest: bytes


def _paragraphs(body):
    start = 0
    for gap in PARAGRAPH.finditer(body):
        yield start, gap.start()
        start = gap.end()
    yield start, len(body)


def split(body, tokenizer):
    """Ưu tiên ranh giới đoạn, câu, từ. Đếm cả tiền tố và token đặc biệt."""
    for start, stop in _paragraphs(body):
        while stop > start and body[stop - 1].isspace():
            stop -= 1
        while start < stop:
            while start < stop and body[start].isspace():
                start += 1
            if start == stop:
                break
            end = min(start + CHAR_LIMIT, stop)
            while True:
                if end < stop:
                    middle = start + (end - start) // 2
                    cut = max(body.rfind(sep, middle, end) for sep in (". ", "! ", "? ", "\n"))
                    if cut < 0:
                        cut = body.rfind(" ", middle, end)
                    if cut > start:
                        end = cut + 1
                while end > start and body[end - 1].isspace():
                    end -= 1
                text = body[start:end]
                ids = tokenizer(prepare(text, query=False), add_special_tokens=True,
                                truncation=False, verbose=False)["input_ids"]
                if len(ids) <= TOKEN_LIMIT:
                    break
                if end == start + 1:
                    raise ValueError("Không thể chia đoạn trong giới hạn token.")
                end = start + (end - start) // 2
            yield Chunk(start, end, len(ids), sha256(text.encode("utf-8")).digest())
            if end == stop:
                break
            if not body[end:min(end + OVERLAP, stop)].strip():
                start = end
                continue
            # Luôn tiến ít nhất nửa đoạn, kể cả khi gặp chuỗi dài không có dấu cách.
            next_start = end - min(OVERLAP, (end - start) // 2)
            space = body.find(" ", next_start, end)
            start = space + 1 if space >= 0 else next_start
