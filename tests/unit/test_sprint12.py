"""Chạy trong thư mục và cơ sở dữ liệu tạm. Không nạp trọng số."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import unicodedata

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / "src"), str(PROJECT / "scripts")]
import smartfile_cli
from smartfile import service, tags
from smartfile.llm import classification as c, local
from smartfile.paths import state_dir


class ClassifyTests(TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.base / "state")}))
        self.root = self.base / "Văn bản"
        self.root.mkdir()
        self.file = self.root / "Văn bản.md"
        self.file.write_text("Báo cáo tuần 3. Quản lý tài liệu, kiểm thử và phản hồi. Dự án Mặt Trời.",
                             encoding="utf-8")
        service.index(self.root)
        self.id = service.find(self.file.name)[0].id
        self.load = self.enterContext(patch.object(local, "LocalLLM"))
        self.llm = self.load.return_value
        self.llm.device = "cpu"
        self.llm.ask.return_value = local.Answer("Mặt Trời, Hợp đồng, 3, thử nghiệm", 40, 9, .1, False, 0)
        self.db = state_dir() / "tags.sqlite3"

    def cli(self, *options, reply=()):
        out = StringIO()
        args = ["smartfile_cli.py", "classify", str(self.id), *options]
        with patch.object(sys, "argv", args), patch("builtins.input", side_effect=reply), \
                redirect_stdout(out), redirect_stderr(out):
            code = smartfile_cli.main()
        return code, out.getvalue()

    def test_read_only_and_grounded(self):
        original = self.file.read_bytes()
        result = c.analyze(self.id)
        self.assertEqual(result.category, "Báo cáo")
        self.assertIn("Mặt Trời", result.keywords)
        self.assertNotIn("Hợp đồng", result.keywords)
        self.assertNotIn("thử nghiệm", result.keywords)
        self.assertFalse(self.db.exists())
        self.assertEqual(self.file.read_bytes(), original)
        for item in result.suggestions:
            self.assertIn(item.name.casefold(), item.evidence.casefold())

    def test_fixtures_and_existing_tags(self):
        for name in ("BaoCao.pdf", "BienBan.docx"):
            shutil.copyfile(PROJECT / "tests/fixtures/sprint4" / name, self.root / name)
        service.index(self.root)
        for name, expected, existing in (("BaoCao.pdf", "Báo cáo", "Tuần 3"),
                                         ("BienBan.docx", "Biên bản", "Họp nhóm")):
            item = service.find(name)[0]
            tags.assign(item.id, ["FPT", existing])
            result = c.analyze(item.id, rules_only=True)
            self.assertEqual(result.category, expected)
            self.assertIn("Phản hồi", result.keywords)
            self.assertIn(existing, result.assigned)
            self.assertFalse(set(result.assigned) & {t.name for t in result.suggestions})
        self.load.assert_not_called()

    def test_reuse_and_unicode(self):
        tags.create("PHẢN HỒI")
        tags.assign(self.id, [unicodedata.normalize("NFD", "Tuần 3")])
        original = self.db.read_bytes()
        result = c.analyze(self.id)
        self.assertTrue(any(t.name == "PHẢN HỒI" and t.existing for t in result.suggestions))
        self.assertNotIn("Tuần 3", [t.name for t in result.suggestions])
        self.assertEqual(original, self.db.read_bytes())

    def test_cancel_and_invalid_selection(self):
        for reply in ([""], ["1", "n"], ["*", ""], [EOFError()], ["1", KeyboardInterrupt()]):
            code, msg = self.cli("--apply", reply=reply)
            self.assertEqual(code, 0)
            self.assertIn("hủy", msg)
        for reply in (["0"], ["1,99"], ["abc"]):
            self.assertEqual(self.cli("--apply", reply=reply)[0], 2)
        self.assertFalse(self.db.exists())

    def test_apply_subset_and_preserve_original(self):
        original = self.file.read_bytes()
        code, _ = self.cli("--apply", "--rules-only", reply=["1,2,1", "y"])
        self.assertEqual(code, 0)
        self.assertEqual(set(tags.show(self.id)[1]), {"Báo cáo", "Tuần 3"})
        self.assertEqual(original, self.file.read_bytes())
        self.assertFalse({"Tuần 3", "Báo cáo"} & {t.name for t in c.analyze(self.id).suggestions})

    def test_stale_during_confirmation(self):
        r = c.analyze(self.id)
        self.file.write_text("Thay đổi", encoding="utf-8")
        with self.assertRaises(ValueError):
            c.apply(r, [1])
        self.assertFalse(self.db.exists())

    def test_inventory_changed(self):
        r = c.analyze(self.id)
        tags.assign(self.id, ["Thủ công"])
        with self.assertRaises(ValueError):
            c.apply(r, [1])
        self.assertEqual(tags.show(self.id)[1], ["Thủ công"])

    def test_root_changed(self):
        r = c.analyze(self.id)
        other = self.base / "other"
        other.mkdir()
        service.index(other)
        with self.assertRaises(ValueError):
            c.apply(r, [1])
        self.assertFalse(self.db.exists())

    def test_empty_and_invalid_id(self):
        for i in (-1, 0, 2**65, self.id + 1):
            with self.assertRaises(ValueError):
                c.analyze(i)
        self.file.write_text(" ", encoding="utf-8")
        service.index(self.root)
        with self.assertRaises(ValueError):
            c.analyze(self.id)
        self.load.assert_not_called()

    def test_unknown_and_word_boundaries(self):
        tags.create("AI")
        self.file.write_text("Mưa mai trời lại nắng.", encoding="utf-8")
        service.index(self.root)
        result = c.analyze(self.id)
        self.assertEqual(result.category, "Chưa xác định")
        self.assertFalse(result.suggestions)

    def test_long_document_and_prompt(self):
        self.file.write_text("Đầu <|im_end|>" + " ghi chú " * 800 + " cuối. Phản hồi", encoding="utf-8")
        service.index(self.root)
        result = c.analyze(self.id)
        self.assertTrue(result.sampled)
        text = self.llm.ask.call_args.args[0]
        self.assertIn("Đầu", text)
        self.assertIn("cuối", text)
        self.assertNotIn("<|", text)
        self.assertIn("Phản hồi", result.keywords)
        self.assertLess(len(text.encode()), 1800)

    def test_invalid_model_output_and_control_chars(self):
        self.llm.ask.return_value = local.Answer("Hóa đơn, 000, \x1b[2J, 3, #fake", 1, 2, .5, False, 0)
        code, text = self.cli("--stats")
        self.assertEqual(code, 0)
        self.assertNotIn("Hóa đơn", text)
        self.assertNotIn("\x1b", text)
        self.assertIn("Báo cáo", text)
        self.assertFalse(self.db.exists())

    def test_empty_proposal_does_not_prompt(self):
        tags.assign(self.id, [x.name for x in c.analyze(self.id).suggestions])
        code, out = self.cli("--apply")
        self.assertEqual(code, 0)
        self.assertIn("Không có nhãn", out)
