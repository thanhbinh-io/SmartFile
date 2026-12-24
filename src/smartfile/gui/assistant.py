"""Tác vụ trợ lý cục bộ, không phụ thuộc Tk."""
from dataclasses import dataclass
from . import library
from .. import repository
from ..llm import classification, local, summary
from ..rag import answer, context


@dataclass(frozen=True)
class Output:
    sections: tuple
    status: str
    sources: tuple = ()
    analysis: classification.Analysis | None = None
    history: tuple = ()


def release_chat(cache):
    used_cuda = any(str(getattr(model, "device", "")).startswith("cuda")
                    for model in cache.values())
    cache.clear()
    if used_cuda:
        import gc
        gc.collect()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except (ImportError, RuntimeError, OSError):
            pass


def chat(question, history=(), device="auto", cache=None):
    question = question.strip()
    local.validate(question, 128)
    llm = cache.get(device) if cache is not None else None
    if llm is None:
        if cache is not None:
            release_chat(cache)
        llm = local.LocalLLM(device=device)
        if cache is not None:
            cache[device] = llm
    result = llm.ask(question, history=history[-local.HISTORY:], max_new_tokens=128)
    turns = (*history, (question, result.text))[-local.HISTORY:]
    note = " · Chạm giới hạn sinh" if result.capped else ""
    sections = tuple(pair for q, text in turns for pair in (("Bạn", q), ("Qwen", text)))
    return Output(sections, f"{llm.device} · {result.output_tokens} token · "
                  f"{result.history_used} lượt trước{note}", history=turns)


def ask(question, root, device="auto"):
    if not question.strip():
        raise ValueError("Nhập câu hỏi về tài liệu.")
    if not root or library.active() != root:
        raise ValueError("Hãy chọn thư mục và tải lại thư viện.")
    ctx = context.build(question, device=device)
    if ctx.root != root:
        raise ValueError("Thư mục đã thay đổi. Hãy tải lại.")
    reply = answer.respond(ctx, device=device)
    sections = [("Bạn", question), (reply.mode, reply.text)]
    sources = []
    for i in reply.refs:
        hit = ctx.sources[i-1]
        sections.append((f"[S{i}]  {hit.path.name}   ·   Đoạn {hit.ordinal}",
                         f"{hit.path}\n\n{hit.excerpt}"))
        sources.append((f"[S{i}] {hit.path.name}", hit))
    if ctx.pending or ctx.skipped_stale or ctx.skipped_size:
        sections.append(("Phạm vi có giới hạn",
                         f"{ctx.pending} tệp cần cập nhật vector · {ctx.skipped_stale} đoạn cũ · "
                         f"{ctx.skipped_size} đoạn vượt giới hạn token."))
    engine = f"Qwen {reply.device}" if reply.device else "Không sinh bằng Qwen"
    return Output(tuple(sections), f"{len(ctx.sources)} đoạn · {engine}", tuple(sources))


def document(hit, task, option=False, device="auto"):
    if hit is None:
        raise ValueError("Chọn một tệp trong thư viện rồi mở lại trợ lý.")
    library_root, relative = repository.lookup(hit.id)
    if library_root / relative != hit.path:
        raise ValueError("Đường dẫn đã đổi. Hãy tìm lại tệp.")
    analysis = None
    if task == "summary":
        result = summary.summarize(hit.id, device=device, rewrite=option)
        sections = [("Trích nguyên văn", "\n\n".join(
            f"[Đoạn {i}] {text}" for i, text in result.excerpts))]
        if result.draft:
            sections.append(("Bản nháp Qwen · Cần đối chiếu với bản gốc", result.draft))
        if any(c.capped for c in result.calls):
            sections.append(("Lưu ý", "Có lượt sinh đạt giới hạn. Bản nháp có thể thiếu ý."))
    elif task == "classify":
        result = classification.analyze(hit.id, device=device, rules_only=option)
        analysis = result
        sections = [("Loại đề xuất", result.category),
                    ("Từ khóa", " · ".join(result.keywords) or "Chưa có"),
                    ("Nhãn đã gắn", " · ".join(result.assigned) or "Chưa có")]
        if result.sampled:
            sections.append(("Lưu ý", "Qwen chỉ đọc mẫu đầu, giữa và cuối văn bản."))
        if not result.suggestions:
            sections.append(("Nhãn đề xuất", "Không có nhãn cần thêm."))
        for i, item in enumerate(result.suggestions, 1):
            sections.append((f"{i}. {item.name}", item.evidence))
    else:
        raise ValueError("Tác vụ không hợp lệ.")
    if result.document.path != hit.path:
        raise ValueError("Tài liệu đã đổi. Hãy tải lại.")
    if result.document.notice:
        sections.append(("Lưu ý", result.document.notice))
    return Output(tuple(sections), result.device, (("Mở bản gốc", hit),), analysis)


def save(analysis, indexes):
    _, labels = classification.apply(analysis, indexes)
    return Output((("Đã gắn nhãn", str(analysis.document.path)),
                   ("Nhãn hiện tại", " · ".join(labels))), "Đã lưu vào SQLite")
