"""Phiên bản, biểu tượng và vị trí mô hình ngoại tuyến."""
from pathlib import Path
import os
import sys
from .paths import state_dir

VERSION = "1.0.0"
ICON = Path(__file__).with_name("smartfile.ico")


def model_root():
    if not getattr(sys, "frozen", False):
        return Path(__file__).resolve().parents[2] / "models"
    config = state_dir() / "model-path.txt"
    try:
        folder = Path(config.read_text(encoding="utf-8").strip())
        if folder.is_absolute():
            return folder
    except (OSError, UnicodeError, ValueError):
        pass
    return state_dir() / "models"


def select_models(folder):
    from tempfile import NamedTemporaryFile
    path = Path(folder).resolve(strict=True)
    if not any((path / name / "snapshots").is_dir() for name in (
        "models--Qwen--Qwen2.5-0.5B-Instruct", "models--intfloat--multilingual-e5-small"
    )):
        raise ValueError("Chọn thư mục models chứa bộ nhớ đệm Qwen hoặc E5.")
    target = state_dir() / "model-path.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(str(path).encode("utf-8"))
    try:
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
