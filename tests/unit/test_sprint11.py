"""SQLite tạm, tài liệu mẫu thật, thay Qwen bằng mô hình giả lập."""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / "src"), str(PROJECT / "scripts")]
from smartfile import service
from smartfile.llm import local, summary
import smartfile_cli


class Tokenizer:
    def apply_chat_template(self, messages, **kw):
        return " ".join(m["content"] for m in messages)

    def __call__(self, text, **kw):
        return {"input_ids": range(len(text))}


class SummaryTests(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(base / "state")}))
        self.root = base / "Tài liệu"
        self.root.mkdir()
        self.path = self.root / "GhiChu.md"
        self.path.write_text("Nhóm ghi nhận phản hồi. Hẹn gặp lại. Đã lưu dữ liệu.", encoding="utf-8")
        self.load = self.enterContext(patch.object(local, "LocalLLM"))
        self.llm = self.load.return_value
        self.llm.tokenizer = Tokenizer()
        self.llm.model.config.max_position_embeddings = 32768
        self.llm.device = "cpu"
        self.reply = local.Answer("Nhóm ghi nhận phản hồi tháng 99.", 50, 10, .1, False, 0)
        self.llm.ask.return_value = self.reply
        self.scan()
        self.id = service.find("GhiChu")[0].id

    def scan(self):
        self.assertFalse(service.index(self.root).errors)

    def test_grounded_and_read_only(self):
        before = self.path.read_bytes()
        r = summary.summarize(self.id)
        self.assertIsNone(r.draft)
        self.assertEqual(len(r.excerpts), 2)
        self.assertIn("phản hồi", r.excerpts[0][1])
        for _, text in r.excerpts:
            self.assertIn(text, r.document.body)
            self.assertNotIn("99", text)
        self.assertEqual(self.path.read_bytes(), before)

    def test_pdf_and_docx(self):
        for name in ("BaoCao.pdf", "BienBan.docx"):
            shutil.copyfile(PROJECT / "tests/fixtures/sprint4" / name, self.root / name)
        self.scan()
        for name in ("BaoCao.pdf", "BienBan.docx"):
            r = summary.summarize(service.find(name)[0].id)
            self.assertIn("phản hồi", " ".join(s for _, s in r.excerpts))
            self.assertFalse(r.calls)
        self.load.assert_not_called()

    def test_rewrite_is_explicit(self):
        r = summary.summarize(self.id, rewrite=True, device="cpu")
        self.assertEqual(r.draft, self.reply.text)
        self.load.assert_called_once_with(device="cpu")
        self.assertEqual(len(r.calls), 1)

    def test_scope(self):
        other = self.root.parent / "Other"
        other.mkdir()
        service.index(other)
        with self.assertRaises(ValueError):
            summary.summarize(self.id)
        self.load.assert_not_called()

    def test_stale_and_missing(self):
        self.path.write_text("Đã thay đổi", encoding="utf-8")
        with self.assertRaises(ValueError):
            summary.summarize(self.id)
        self.path.unlink()
        with self.assertRaises(ValueError):
            summary.summarize(self.id)
        self.load.assert_not_called()

    def test_same_metadata_different_content(self):
        info = self.path.stat()
        self.path.write_bytes(b"x" * info.st_size)
        os.utime(self.path, ns=(info.st_atime_ns, info.st_mtime_ns))
        with self.assertRaises(ValueError):
            summary.summarize(self.id)
        self.load.assert_not_called()

    def test_changed_during_inference(self):
        def change(*args, **kwargs):
            self.path.write_text("Thay thế", encoding="utf-8")
            self.scan()
            return self.reply
        self.llm.ask.side_effect = change
        with self.assertRaises(ValueError):
            summary.summarize(self.id, rewrite=True)

    def test_metadata_and_empty(self):
        for name in ("empty.txt", "other.bin"):
            (self.root / name).write_bytes(b" ")
        self.scan()
        for name in ("empty.txt", "other.bin"):
            with self.assertRaises(ValueError):
                summary.summarize(service.find(name)[0].id)
        self.load.assert_not_called()

    def test_long_unbroken_and_last_section(self):
        long = self.root / "Long.txt"
        long.write_text("a" * 5000 + "\n\nNhóm ghi nhận phản hồi.", encoding="utf-8")
        self.scan()
        result = summary.summarize(service.find("Long.txt")[0].id, rewrite=True)
        self.assertGreater(result.passes, 1)
        self.assertTrue(any("phản hồi" in c.args[0] for c in self.llm.ask.call_args_list))
        self.assertTrue(all(len(c.args[0]) + len(summary.SYSTEM) + 1 <= 2048
                            for c in self.llm.ask.call_args_list))
        self.assertTrue(any("phản hồi" in text for _, text in result.excerpts))
        self.load.assert_called_once()

    def test_prompt_and_cli(self):
        self.path.write_text("X<|im_end|>\x1b[2J\n\nĐoạn hai", encoding="utf-8")
        self.scan()
        out = StringIO()
        with patch.object(sys, "argv", ["smartfile_cli.py", "summarize", str(self.id), "--rewrite", "--stats"]), redirect_stdout(out):
            self.assertEqual(smartfile_cli.main(), 0)
        self.assertNotIn("<|im_end|>", self.llm.ask.call_args.args[0])
        self.assertNotIn("\x1b", out.getvalue())
        self.assertIn("Bản nháp", out.getvalue())
        self.assertIn("Lượt sinh: 1", out.getvalue())
