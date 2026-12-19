import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from smartfile.gui import management as mg
from smartfile.retrieval.semantic import Hit, Results


class ManagementTests(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(base / "state")))
        self.root = base / "Học tập"
        self.root.mkdir()
        (self.root / "A.md").write_text("Tổng hợp phản hồi.", encoding="utf8")
        (self.root / "B.txt").write_text("Tin.", encoding="utf8")
        mg.scan(self.root)
        self.a, self.b = self.find().hits

    def find(self, query="", kind="Tất cả tệp", order="Tên A–Z", mode="Từ khóa", **values):
        return mg.search(query, kind, order, mode, values)

    def test_rescan(self):
        self.a.path.write_text("Mới", encoding="utf8")
        mg.scan(self.root)
        self.assertFalse(self.find("phản hồi").hits)
        self.assertEqual(self.find("mới").hits[0].path, self.a.path)

    def test_label_lifecycle(self):
        mg.change(self.a, "Học nhóm")
        self.assertEqual(mg.details(self.a)[0], ("Học nhóm",))
        self.assertEqual(self.find(tag="Học nhóm").hits[0].id, self.a.id)
        mg.change(self.a, "Học nhóm", True)
        self.assertFalse(self.find(tag="Học nhóm").hits)

    def test_invalid_label(self):
        with self.assertRaises(ValueError):
            mg.change(self.a, " ")

    def test_scope_changed(self):
        other = self.root.parent / "Khác"
        other.mkdir()
        mg.scan(other)
        with self.assertRaises(ValueError):
            mg.change(self.a, "Nhóm")
        with self.assertRaises(ValueError):
            mg.build(self.root)

    def test_filters(self):
        self.assertEqual(self.find(max_size="6B", from_date="2000-01-01").hits, [self.b])
        self.assertFalse(self.find(kind="Markdown", max_size="6B").hits)

    def test_bad_ranges(self):
        for opts in (dict(min_size="5MB", max_size="1KB"),
                     dict(from_date="2026-03-01", to_date="2025-01-01")):
            with self.assertRaises(ValueError):
                self.find(**opts)

    def test_empty_query_does_not_load_e5(self):
        with patch.object(mg.semantic, "find") as call:
            self.assertEqual(len(self.find(mode="Ngữ nghĩa").hits), 2)
            call.assert_not_called()

    def test_hybrid_metadata_filter(self):
        fake = Results(self.root, 1, [Hit(h.id, h.path, 1, "Văn bản", .9, .5, .82)
                                     for h in (self.a, self.b)])
        with patch.object(mg.semantic, "find", return_value=fake) as call:
            page = self.find("ý kiến", mode="Kết hợp", max_size="6B", order="Liên quan")
        self.assertTrue(call.call_args.kwargs["hybrid"])
        self.assertEqual([h.id for h in page.hits], [self.b.id])
        self.assertEqual(page.pending, 1)

    def test_semantic_rank(self):
        fake = Results(self.root, 0, [Hit(h.id, h.path, 1, "Văn bản", .9, 0, .9)
                                      for h in (self.b, self.a)])
        with patch.object(mg.semantic, "find", return_value=fake):
            result = self.find("ý kiến", mode="Ngữ nghĩa", order="Liên quan")
            self.assertEqual(result.hits[0].id, self.b.id)
            result = self.find("ý kiến", mode="Ngữ nghĩa", order="Tên A–Z")
            self.assertEqual(result.hits[0].id, self.a.id)

    def test_wrong_semantic_root(self):
        with patch.object(mg.semantic, "find", return_value=Results(self.root.parent, 0, [])):
            with self.assertRaises(ValueError):
                self.find("ý kiến", mode="Ngữ nghĩa")

    def test_preview_end(self):
        text = "Báo cáo dài. " * 20 + "Ghi nhận phản hồi sau buổi trình diễn."
        short = mg.preview(text, "ý kiến buổi trình diễn")
        self.assertIn("sau buổi trình diễn", short)
        self.assertLessEqual(len(short), 142)
