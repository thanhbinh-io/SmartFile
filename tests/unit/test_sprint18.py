"""Kiểm thử trợ lý trên SQLite tạm, không yêu cầu Tk hay mô hình."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from smartfile import service, tags
from smartfile.gui import assistant as ai
from smartfile.llm import local
from smartfile.rag import context
from smartfile.retrieval.semantic import Hit


class AssistantTests(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(base / "state")))
        self.folder = base / "Mẫu"
        self.folder.mkdir()
        self.doc = self.folder / "B.txt"
        self.doc.write_text("Báo cáo tuần 3. Nhóm ghi nhận phản hồi.", encoding="utf8")
        service.index(self.folder)
        self.hit = service.find("B.txt")[0]
        self.model = self.enterContext(patch.object(local, "LocalLLM"))
        llm = self.model.return_value
        llm.device = "cpu"
        llm.ask.return_value = local.Answer("Chào bạn", 15, 3, .3, False, 0)

    def test_chat_isolation(self):
        with patch.object(context, "build", side_effect=AssertionError):
            reply = ai.chat("Xin chào", device="cpu")
        self.assertEqual(reply.history, (("Xin chào", "Chào bạn"),))
        self.model.assert_called_once_with(device="cpu")

    def test_bounded_history(self):
        previous = tuple((str(i), "ok") for i in range(7))
        reply = ai.chat("Chào", previous)
        self.assertEqual(len(reply.history), local.HISTORY)
        self.assertEqual(self.model.return_value.ask.call_args.kwargs["history"],
                         previous[-local.HISTORY:])

    def test_empty_chat(self):
        with self.assertRaises(ValueError):
            ai.chat("  ")
        self.model.assert_not_called()

    def test_summary(self):
        result = ai.document(self.hit, "summary")
        self.assertIn("phản hồi", result.sections[0][1])
        self.assertEqual(result.sources[0][1], self.hit)
        self.model.assert_not_called()

    def test_missing_selection(self):
        with self.assertRaises(ValueError):
            ai.document(None, "summary")

    def test_proposals_do_not_write(self):
        out = ai.document(self.hit, "classify", True)
        self.assertEqual(out.analysis.category, "Báo cáo")
        self.assertEqual(tags.inventory(self.hit.id)[1], ())
        self.model.assert_not_called()

    def test_save_only_selected(self):
        result = ai.document(self.hit, "classify", True).analysis
        ai.save(result, [2])
        self.assertEqual(tags.inventory(self.hit.id)[1], (result.suggestions[1].name,))

    def test_changed_file(self):
        result = ai.document(self.hit, "classify", True).analysis
        self.doc.write_text("Đã chỉnh sửa.", encoding="utf8")
        with self.assertRaises(ValueError):
            ai.save(result, [1])
        self.assertEqual(tags.inventory(self.hit.id)[1], ())

    def test_changed_tags(self):
        result = ai.document(self.hit, "classify", True).analysis
        tags.assign(self.hit.id, ["Học tập"])
        with self.assertRaises(ValueError):
            ai.save(result, [1])
        self.assertEqual(tags.inventory(self.hit.id)[1], ("Học tập",))

    def test_changed_root(self):
        with self.assertRaises(ValueError):
            ai.ask("Tài liệu gì?", self.folder.parent)

    def test_no_hits(self):
        result = context.Context(self.folder, (), "", 0, 2048, 1, 0, 0)
        with patch.object(context, "build", return_value=result):
            reply = ai.ask("Tài liệu gì?", self.folder)
        self.assertFalse(reply.sources)
        self.assertIn("cập nhật vector", reply.sections[-1][1])
        self.model.assert_not_called()

    def test_source_ids_not_renumbered(self):
        hits = tuple(Hit(i, self.folder / f"{i}.md", 3, "Trích đoạn", .8, .5, .74)
                     for i in (5, 8))
        result = context.Context(self.folder, hits, "", 120, 2048, 0, 0, 0)
        response = ai.answer.Reply("Trích", "Trích đoạn [S2]", (2,), answered=True)
        with patch.object(context, "build", return_value=result), \
             patch.object(ai.answer, "respond", return_value=response):
            out = ai.ask("Nội dung?", self.folder)
        self.assertEqual(out.sources[0], ("[S2] 8.md", hits[1]))
        self.assertIn("Đoạn 3", out.sections[-1][0])

    def test_unverified_draft_hidden(self):
        q = "Doanh thu?"
        h = Hit(1, self.doc, 1, "Báo cáo", .8, .5, .74)
        result = context.Context(self.folder, (h,), context._prompt(q, (h,)), 50, 2048, 0, 0, 0)
        with patch.object(context, "build", return_value=result), patch.object(context, "_fresh", return_value=True):
            out = ai.ask(q, self.folder)
        self.assertNotIn("Chào bạn", str(out.sections))
        self.assertFalse(out.sources)
