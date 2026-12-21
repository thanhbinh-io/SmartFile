"""Mã hóa truy vấn và đoạn văn ngắn bằng multilingual-e5-small."""
from pathlib import Path
import unicodedata

MODEL_ID = "intfloat/multilingual-e5-small"
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
MODEL_FILES = (
    "config.json", "tokenizer_config.json", "special_tokens_map.json",
    "tokenizer.json", "sentencepiece.bpe.model", "model.safetensors",
)
DIMENSION = 384
MAX_TOKENS = 512


def model_directory(cache: Path, download: bool = False) -> Path:
    from huggingface_hub import hf_hub_download
    from huggingface_hub.errors import LocalEntryNotFoundError

    try:
        for name in MODEL_FILES:
            path = hf_hub_download(
                repo_id=MODEL_ID, filename=name, revision=REVISION,
                cache_dir=str(cache), local_files_only=not download, token=False,
            )
    except LocalEntryNotFoundError as exc:
        if download:
            raise RuntimeError("Tải E5 chưa xong. Kiểm tra mạng rồi chạy lại với --download.") from exc
        raise RuntimeError("Thiếu mô hình. Chạy python scripts/embedding_demo.py --download") from exc
    # Giữ đường dẫn snapshot, không lần theo symlink của từng tệp vào blobs.
    return Path(path).parent


def prepare(text: str, *, query: bool) -> str:
    text = unicodedata.normalize("NFC", text.strip())
    if not text:
        raise ValueError("Truy vấn và đoạn văn phải có nội dung.")
    return ("query: " if query else "passage: ") + text


def pool(hidden, mask):
    """Bỏ phần đệm, lấy trung bình token và chuẩn hóa mỗi vector về độ dài 1."""
    import torch

    weights = mask.unsqueeze(-1).to(hidden.dtype)
    mean = (hidden * weights).sum(dim=1) / weights.sum(dim=1).clamp_min(1)
    return torch.nn.functional.normalize(mean.float(), dim=1)


class E5Encoder:
    def __init__(self, directory: Path, device: str = "auto"):
        import torch
        from transformers import AutoModel, AutoTokenizer

        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        if device not in ("cuda", "cpu") or (device == "cuda" and not torch.cuda.is_available()):
            raise ValueError("Thiết bị không khả dụng. Thử --device cpu.")
        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(
            directory, local_files_only=True, trust_remote_code=False
        )
        self.model = AutoModel.from_pretrained(
            directory, local_files_only=True, trust_remote_code=False, use_safetensors=True
        ).eval().to(device)
        if self.model.config.hidden_size != DIMENSION:
            raise ValueError("Sai kích thước vector của multilingual-e5-small.")

    def _encode(self, texts, *, query=False):
        import torch

        batch = self.tokenizer(texts, padding=True, truncation=False, return_tensors="pt")
        if batch["input_ids"].shape[1] > MAX_TOKENS:
            if query:
                raise ValueError("Câu hỏi vượt 512 token E5 tính cả tiền tố. Hãy rút ngắn câu hỏi.")
            raise ValueError("Vượt 512 token gồm tiền tố và token đặc biệt. Hãy chia đoạn ngắn hơn.")
        batch = batch.to(self.device)
        with torch.inference_mode():
            hidden = self.model(**batch).last_hidden_state
            return pool(hidden, batch["attention_mask"]).cpu()

    def encode_query(self, text: str):
        return self._encode([prepare(text, query=True)], query=True)[0]

    def encode_passages(self, texts: list[str], batch_size: int = 4):
        import torch

        if not texts or batch_size < 1:
            raise ValueError("Cần ít nhất một đoạn văn và batch_size dương.")
        batches = []
        for i in range(0, len(texts), batch_size):
            batch = [prepare(t, query=False) for t in texts[i:i + batch_size]]
            batches.append(self._encode(batch))
        return torch.cat(batches)
