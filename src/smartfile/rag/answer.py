"""Hỏi đáp trên Context của Sprint 13. Chỉ xuất nội dung đối chiếu được."""
from collections import Counter
from dataclasses import dataclass
import json
import re
from time import perf_counter
import unicodedata

from .. import filters, repository
from ..llm import local
from . import context


@dataclass(frozen=True)
class Reply:
    mode: str
    text: str
    refs: tuple[int, ...] = ()
    device: str = ""
    load_seconds: float = 0.
    seconds: float = 0.
    output_tokens: int = 0
    answered: bool = False


def validate(question, max_new_tokens):
    local.validate(question, max_new_tokens)


def _norm(s):
    return " ".join(unicodedata.normalize("NFC", s).casefold().split())


def _words(text):
    return set(re.findall(r"[^\W_]+", _norm(text)))


def _assignments(question, sources):
    """Đọc bảng hai cột mà bộ đọc DOCX xuất thành từng dòng."""
    match = re.fullmatch(
        r"ai (?:là người )?(?:chịu trách nhiệm|phụ trách|thực hiện|đảm nhiệm) (.+)",
        _norm(question).rstrip(" ?."))
    if not match:
        return []
    task = match[1].removeprefix("việc ")
    found = []
    for i, hit in enumerate(sources, 1):
        lines = [line.strip() for line in hit.excerpt.splitlines()]
        for pos, label in enumerate(lines[:-1]):
            if _norm(label) not in {"công việc", "nhiệm vụ"}:
                continue
            if _norm(lines[pos + 1]) not in {"người phụ trách", "người thực hiện", "phụ trách"}:
                continue
            cells = lines[pos + 2:]
            if len(cells) % 2 and cells[-1].endswith((".", "!", "?")):
                cells = cells[:-1]
            if len(cells) % 2 or not all(cells):
                continue
            for title, who in zip(cells[::2], cells[1::2]):
                if (_norm(title).rstrip(".") == task and len(who) <= 100
                        and not re.search(r"[\[\]<>]", title + who)
                        and _norm(who) not in {"-", "?", "chưa rõ", "chưa phân công"}):
                    found.append((i, title, who))
    return found


_TIME = re.compile(
    r"\b(?:(?:sau|trước|trong|vào|lúc|khi)\s+(?:khi|buổi|cuộc|phiên|đợt|lễ|giờ|ngày|"
    r"tháng|tuần|năm|sáng|chiều|tối|quý|thứ|hôm|dịp|lần)|"
    r"(?:ngày|tháng|năm|tuần|quý|thứ)\s+\d+|(?:lúc|vào)\s+\d{1,2}(?:h|:\d{2}| giờ)|"
    r"hôm (?:qua|nay)|ngày mai|\d{1,2}/\d{1,2}/\d{4})\b")
_NUMBERS = "không một hai ba bốn năm sáu bảy tám chín mười trăm nghìn ngàn triệu tỷ"
_NUMBER = (r"(?:\d+|(?:" + "|".join(_NUMBERS.split()) + r")"
           r"(?: (?:mươi|lẻ|linh|mốt|tư|lăm|" + "|".join(_NUMBERS.split()) + r"))*)")


def _count_quote(question, sources):
    match = re.fullmatch(r"(.+?) (?:bao nhiêu|mấy) (.+)", _norm(question).rstrip(" ?."))
    if not match or len(match[1].split()) < 2:
        return None
    prefix, unit = match[1] + " ", match[2]
    if not unit.split()[0].isalpha():
        return None
    pattern = _NUMBER + r" (?:bản |chiếc |cái |tờ |quyển )?" + re.escape(unit)
    candidates = []
    for i, hit in enumerate(sources, 1):
        for raw in re.split(r"(?<=[.!?])\s+|\n+", hit.excerpt):
            quote = raw.strip()
            value = _norm(quote)
            if not value.startswith(prefix):
                continue
            if (not value.endswith(".") or len(value) > 400 or re.search(r"[\[\]<>?]", quote)
                    or not re.fullmatch(pattern, value[len(prefix):-1])
                    or not _relevant(question, quote)):
                return None
            candidates.append((i, quote))
    if len(candidates) > 1:
        return "Chưa đủ căn cứ", "Có nhiều câu phù hợp. Hãy đối chiếu các nguồn.", (), False
    if len(candidates) == 1:
        i, quote = candidates[0]
        return "SmartFile trích số lượng từ nguồn", f"{quote} [S{i}]", (i,), True
    return None


def _has_time(text):
    # Một mốc thời gian trong tên thư mục không xác nhận thời điểm hành động.
    value = _norm(text)
    for match in _TIME.finditer(value):
        before = re.split(r"[,;.!?]", value[:match.start()])[-1]
        if re.search(r"\b(?:thư mục|tệp|tập tin|file|folder|đường dẫn|có tên|đặt tên|tên là)\b",
                     before):
            continue
        return True
    return False


def _relevant(question, text):
    # Chỉ là kiểm tra giao từ, không coi điểm tương đồng là xác suất đúng.
    ignore = _words("là gì ai nào như thế sao bao nhiêu của do các một đã sẽ đang trong "
                    "và có về thì cho biết được hay tại theo từ những vào này hãy")
    terms = _words(question) - ignore
    seen = _words(text)
    if "khi nào" in _norm(question):
        if not _has_time(text):
            return False
    if _norm(text).endswith("?"):
        return False
    # Một câu trùng chủ đề nhưng thiếu số lượng chưa trả lời được câu hỏi định lượng.
    if re.search(r"\b(bao nhiêu|mấy)\b", _norm(question)):
        quantities = _words(_NUMBERS + " mốt tư lăm")
        def counts(value):
            return Counter(w for w in re.findall(r"[^\W_]+", _norm(value))
                           if w.isdigit() or w in quantities)
        extra = counts(text) - counts(question)
        if not extra:
            return False
        # Đối chiếu đơn vị, tránh lấy số tuần hoặc ngày thay số buổi.
        unit = re.search(r"\b(?:bao nhiêu|mấy)\s+(.+)", _norm(question).rstrip(" ?."))
        if unit and unit[1].split()[0] not in {"trong", "vào", "tại", "ở", "cho", "về", "là"}:
            noun = re.split(r" (?:trong|vào|tại|ở|cho|về|của|được|đã) ", unit[1])[0]
            pattern = r"\b(" + _NUMBER + r") (?:bản |chiếc |cái |tờ |quyển )?" + re.escape(noun) + r"\b"
            if not any(extra.keys() & _words(m[1]) for m in re.finditer(pattern, _norm(text))):
                return False
    return (bool(terms) and len(terms & seen) * 2 >= len(terms)
            and all(t in seen for t in terms if t.isdigit()))


def _key(text):
    return _norm(text).strip(' "“”').rstrip(".!?").strip(' "“”')


def _verified(draft, question, sources):
    """Mỗi dòng là một câu nguyên văn và một mã hợp lệ. Không đoán mã bị thiếu."""
    if draft.capped:
        return None
    lines, refs = [], []
    for line in draft.text.strip().splitlines():
        if not line.strip():
            continue
        m = re.fullmatch(r"\s*(?:[-*] )?([^\[\]]+?)\s*\[S([1-9]\d?)\]\.?\s*", line)
        if not m or int(m[2]) > len(sources):
            return None
        idx = int(m[2])
        excerpt = sources[idx - 1].excerpt
        # Giữ nguyên cả câu, tránh biến "không đạt" thành "đạt" khi cắt chữ.
        sentences = re.split(r"(?<=[.!?])\s+|\n+", excerpt)
        quote = next((s.strip() for s in sentences if _key(s) == _key(m[1])), "")
        if not quote or not _relevant(question, quote):
            return None
        lines.append(f"{quote} [S{idx}]")
        refs.append(idx)
    if lines:
        return "Qwen chọn câu trích nguyên văn", " ".join(dict.fromkeys(lines)), tuple(dict.fromkeys(refs))
    return None


def _check_sources(result, ext, tag):
    if not all(context._fresh(hit) for hit in result.sources):
        raise RuntimeError("Nguồn đã thay đổi. Hãy chạy scan, vector build rồi hỏi lại.")
    selection = filters.build(ext=ext, tag=tag)
    if selection.constrained:
        ids = {row["id"] for row, _ in repository.matches("", "", selection)}
        if any(hit.id not in ids for hit in result.sources):
            raise RuntimeError("Phạm vi hoặc nhãn đã thay đổi. Hãy hỏi lại.")


def _from_table(rows):
    refs = tuple(dict.fromkeys(i for i, _, _ in rows))
    if len({_norm(who) for _, _, who in rows}) > 1:
        return ("Chưa đủ căn cứ", "Các nguồn ghi người phụ trách khác nhau. "
                + " ".join(f"[S{i}]" for i in refs), refs)
    i, title, who = rows[0]
    text = f"{who} chịu trách nhiệm {title[0].lower()}{title[1:].rstrip('.')}. [S{i}]"
    return "Theo bảng phân công", text, (i,)


def _direct_quote(question, sources):
    """Chỉ chọn nguyên câu duy nhất bắt đầu bằng đủ cụm từ được hỏi."""
    match = re.fullmatch(r"(.+) (gì|khi nào)", _norm(question).rstrip(" ?"))
    if not match or len(match[1].split()) < 4:
        return None
    prefix = match[1] + " "
    candidates = []
    for i, hit in enumerate(sources, 1):
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", hit.excerpt):
            quote = sentence.strip()
            value = _norm(quote)
            if not value.startswith(prefix):
                continue
            if (not quote.endswith(".") or len(quote) > 400
                    or re.search(r"[\[\]<>?]|\.\.\.", quote)):
                return None
            tail = value[len(prefix):].rstrip(".")
            if not tail or re.search(r"\b(?:không|chưa|gì|khi nào)\b", tail):
                return None
            if match[2] == "khi nào" and not (_TIME.match(tail) and _has_time(quote)):
                return None
            candidates.append((i, quote))
    if len(candidates) == 1:
        i, quote = candidates[0]
        return "SmartFile trích trực tiếp từ nguồn", f"{quote} [S{i}]", (i,), True
    return None


def _select(question, sources, draft):
    count = _count_quote(question, sources)
    if count:
        return count
    verified = _verified(draft, question, sources)
    if verified:
        return (*verified, True)

    # Nếu thiếu mã, chỉ trả về câu gốc khi chính xác một nguồn chứa cả câu.
    if not draft.capped and not re.search(r"[\[\]\n]", draft.text):
        matches = [(i, s.strip()) for i, h in enumerate(sources, 1)
                   for s in re.split(r"(?<=[.!?])\s+|\n+", h.excerpt)
                   if s.strip() and _key(s) == _key(draft.text) and _relevant(question, s)]
        if len(matches) == 1:
            i, quote = matches[0]
            return "SmartFile đối chiếu nguyên câu", f"{quote} [S{i}]", (i,), True

    direct = _direct_quote(question, sources)
    if direct:
        return direct
    # Phần này chỉ in đoạn liên quan để tự đối chiếu, không gán nguồn cho bản nháp.
    related = tuple(i for i, h in enumerate(sources, 1) if _relevant(question, h.excerpt))
    if related:
        return ("Chưa xác minh được câu trả lời của Qwen",
                "Đoạn có từ khóa liên quan " + " ".join(f"[S{i}]" for i in related), related, False)
    return "Chưa đủ căn cứ", "Không đủ thông tin trong các đoạn đã tìm được để trả lời.", (), False


def respond(result, *, device="auto", max_new_tokens=128, tag=(), ext=()):
    if not result.sources:
        return Reply("Chưa có nguồn", "Không có đoạn phù hợp với các điều kiện hiện tại.")
    data = json.loads(result.prompt)
    question = data["cau_hoi"]
    validate(question, max_new_tokens)
    if context._prompt(question, result.sources) != result.prompt:
        raise ValueError("Mã nguồn và ngữ cảnh không khớp. Hãy truy hồi lại.")
    rows = _assignments(question, result.sources)
    if rows:
        _check_sources(result, ext, tag)
        return Reply(*_from_table(rows), answered=len({_norm(who) for _, _, who in rows}) == 1)
    try:
        start = perf_counter()
        llm = local.LocalLLM(device=device)
        load_seconds = perf_counter() - start
        draft = llm.ask(result.prompt, system=context.SYSTEM, max_new_tokens=max_new_tokens)
    except ImportError as exc:
        raise RuntimeError(f"Kiểm tra môi trường Python của Sprint 10. {exc}") from exc
    _check_sources(result, ext, tag)
    mode, text, refs, answered = _select(question, result.sources, draft)
    return Reply(mode, text, refs, llm.device, load_seconds, draft.seconds, draft.output_tokens, answered)
