"""Khởi chạy SmartFile bản đóng gói."""
import sys
import os
from pathlib import Path

def main():
    from smartfile.release import VERSION, ICON
    from smartfile.gui.app import main as gui
    if sys.argv[1:] == ["--self-test"]:
        import tkinter as tk
        import pypdf, docx, watchdog, psutil
        from smartfile.gui import panel, duplicates, structure
        from smartfile.rag import answer
        if os.getenv("SMARTFILE_TEST_AI") == "1":
            import torch, transformers, safetensors, huggingface_hub
            from transformers import Qwen2ForCausalLM, XLMRobertaModel, AutoTokenizer
        if not ICON.is_file() or not VERSION:
            raise RuntimeError("Thiếu tài nguyên đóng gói.")
        w = tk.Tk()
        w.withdraw()
        if sys.platform == "win32":
            w.iconbitmap(default=str(ICON))
        w.update_idletasks()
        w.destroy()
        return
    gui()

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        import traceback
        if sys.argv[1:] == ["--self-test"] and os.getenv("SMARTFILE_TEST_LOG"):
            Path(os.environ["SMARTFILE_TEST_LOG"]).open("x", encoding="utf-8").write(traceback.format_exc())
            sys.exit(1)
        from tkinter import messagebox
        messagebox.showerror("SmartFile", str(error))
        sys.exit(1)
