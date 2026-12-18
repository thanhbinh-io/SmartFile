"""Nạp Qwen từ cache của Notebook 01. Không truy cập chỉ mục hay ghi hội thoại."""
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
import re

MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
CACHE = Path(__file__).resolve().parents[3] / "models"
WEIGHTS = "model.safetensors"
WEIGHT_BYTES = 988_097_824
REQUIRED = ("config.json", "tokenizer_config.json", "tokenizer.json", WEIGHTS)
FILES = ("generation_config.json", "merges.txt", "vocab.json", *REQUIRED)
MAX_INPUT = 2048
MAX_NEW = 512
HISTORY = 3
SYSTEM = ("Bạn là trợ lý AI cục bộ. Trả lời ngắn gọn bằng tiếng Việt, không lặp ý. "
          "Nếu thiếu dữ kiện, hãy nói rõ. Bạn không có quyền đọc tệp của người dùng.")


def _complete(folder):
    return (all((folder / name).is_file() and (folder / name).stat().st_size > 0
                for name in REQUIRED)
            and (folder / WEIGHTS).stat().st_size == WEIGHT_BYTES)


def cached():
    """Ưu tiên bản cố định, sau đó tìm bản tương thích Notebook 01 đã tải."""
    base = CACHE / ("models--" + MODEL_ID.replace("/", "--"))
    snapshots = base / "snapshots"
    if not snapshots.is_dir():
        return None
    refs = base / "refs" / "main"
    preferred = [REVISION]
    if refs.is_file():
        preferred.append(refs.read_text(encoding="utf-8").strip())
    preferred.extend(sorted(p.name for p in snapshots.iterdir() if p.is_dir()))
    for rev in dict.fromkeys(preferred):
        if re.fullmatch("[0-9a-f]{40}", rev) and _complete(snapshots / rev):
            return snapshots / rev
    return None


def download():
    """Điểm duy nhất yêu cầu mạng. Không nhận câu hỏi hoặc nội dung tệp."""
    folder = cached()
    if folder is not None:
        return folder
    from huggingface_hub import hf_hub_download
    for filename in FILES:
        try:
            path = hf_hub_download(repo_id=MODEL_ID, revision=REVISION, filename=filename,
                                   cache_dir=str(CACHE), token=False)
            if filename == WEIGHTS and Path(path).stat().st_size != WEIGHT_BYTES:
                hf_hub_download(repo_id=MODEL_ID, revision=REVISION, filename=filename,
                                cache_dir=str(CACHE), token=False, force_download=True)
        except Exception as exc:
            raise RuntimeError(f"Không tải được {filename}. Kiểm tra mạng, dung lượng đĩa "
                               f"và quyền ghi cache rồi chạy lại llm download. ({type(exc).__name__})") from exc
    folder = cached()
    if folder is None:
        raise RuntimeError("Cache Qwen chưa đủ. Kiểm tra thư mục models và chạy lại llm download.")
    return folder


@dataclass(frozen=True)
class Answer:
    text: str
    input_tokens: int
    output_tokens: int
    seconds: float
    capped: bool
    history_used: int


def validate(prompt, max_new_tokens):
    if not prompt.strip():
        raise ValueError("Hãy nhập câu hỏi.")
    if not 1 <= max_new_tokens <= MAX_NEW:
        raise ValueError(f"--max-new-tokens phải từ 1 đến {MAX_NEW}.")


class LocalLLM:
    def __init__(self, device="auto"):
        folder = cached()
        if folder is None:
            raise ValueError("Thiếu Qwen. Chạy python scripts/smartfile_cli.py llm download")
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        if device not in ("cpu", "cuda") or (device == "cuda" and not torch.cuda.is_available()):
            raise ValueError("CUDA không khả dụng. Dùng --device cpu.")
        self.device = device
        self.dtype = torch.float16 if device == "cuda" else torch.float32
        self.tokenizer = AutoTokenizer.from_pretrained(
            folder, local_files_only=True, trust_remote_code=False)
        try:
            self.model = AutoModelForCausalLM.from_pretrained(
                folder, dtype=self.dtype, local_files_only=True,
                trust_remote_code=False, use_safetensors=True
            ).eval().to(device)
        except torch.cuda.OutOfMemoryError as exc:
            raise RuntimeError("Không đủ VRAM để nạp Qwen. Thử lại với --device cpu.") from exc

    def _inputs(self, question, history, max_new_tokens, system):
        recent = list(history[-HISTORY:])
        limit = min(MAX_INPUT, self.model.config.max_position_embeddings - max_new_tokens)
        while True:
            messages = [{"role": "system", "content": system}]
            for question_before, reply in recent:
                messages.extend([{"role": "user", "content": question_before},
                                 {"role": "assistant", "content": reply}])
            messages.append({"role": "user", "content": question})
            rendered = self.tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True)
            batch = self.tokenizer(rendered, add_special_tokens=False, return_tensors="pt",
                                   return_attention_mask=True, truncation=False)
            if batch["input_ids"].shape[1] <= limit:
                return batch, len(recent)
            if not recent:
                raise ValueError(f"Câu hỏi quá dài. Giới hạn {limit} token tính cả mẫu hội thoại.")
            recent.pop(0)

    def ask(self, question, *, history=(), max_new_tokens=128, system=SYSTEM):
        import torch
        validate(question, max_new_tokens)
        batch, used = self._inputs(question.strip(), history, max_new_tokens, system)
        length = batch["input_ids"].shape[1]
        try:
            batch = batch.to(self.device)
            start = perf_counter()
            with torch.inference_mode():
                output = self.model.generate(
                    input_ids=batch["input_ids"], attention_mask=batch["attention_mask"],
                    max_new_tokens=max_new_tokens, do_sample=False, use_cache=True,
                    temperature=1.0, top_p=1.0, top_k=50, repetition_penalty=1.15,
                    pad_token_id=self.tokenizer.pad_token_id,
                )
            ids = output[0, length:].tolist()
            elapsed = perf_counter() - start
        except torch.cuda.OutOfMemoryError as exc:
            raise RuntimeError("Hết VRAM khi sinh câu trả lời. Thử lại với --device cpu.") from exc
        text = self.tokenizer.decode(ids, skip_special_tokens=True).strip()
        if not text:
            raise RuntimeError("Qwen không sinh văn bản. Thử diễn đạt lại hoặc tăng --max-new-tokens.")
        stopped = ids[-1] in (self.tokenizer.eos_token_id, self.tokenizer.pad_token_id)
        return Answer(text, length, len(ids), elapsed, len(ids) >= max_new_tokens and not stopped, used)
