"""CLI và xếp hạng với SQLite thật, vector giả lập, không tải trọng số."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / "src"), str(PROJECT / "scripts")]
from smartfile import service, tags, vector_store
from smartfile.embeddings import e5
from smartfile.retrieval import semantic
from smartfile.watcher import sync
import smartfile_cli


def vector(score):
    return [score, math.sqrt(1 - score**2)] + [0.] * 382


class SemanticTests(TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.base / "state")}))
        self.root = self.base / "Docs"
        self.root.mkdir()
        self.a = self.root / "A.md"
        self.b = self.root / "B.txt"
        self.a.write_text("Giới thiệu\n\nGhi chép\n\nKết luận", encoding="utf-8")
        self.b.write_text("Tổng hợp phản hồi sau buổi trình diễn", encoding="utf-8")
        self.assertFalse(service.index(self.root).errors)
        self.encoder = Mock()
        self.encoder.tokenizer.side_effect = lambda text, **kw: {"input_ids": text.split()}
        scores = {"Giới thiệu": .2, "Ghi chép": .90, "Kết luận": .87}
        self.encoder.encode_passages.side_effect = lambda texts: SimpleNamespace(
            tolist=lambda: [vector(scores.get(t, .84)) for t in texts])
        self.encoder.encode_query.return_value.tolist.return_value = vector(1.)
        self.enterContext(patch.object(vector_store, "_load", return_value=self.encoder))
        self.directory = self.enterContext(patch.object(e5, "model_directory", return_value=self.base))
        self.load = self.enterContext(patch.object(e5, "E5Encoder", return_value=self.encoder))
        self.build()

    def build(self):
        vector_store.build()
        self.encoder.reset_mock()

    def test_top_k_distinct_and_best_chunk(self):
        hits = semantic.find("họp", top_k=2).hits
        self.assertEqual([h.path for h in hits], [self.a, self.b])
        self.assertEqual((hits[0].ordinal, hits[0].excerpt), (2, "Ghi chép"))
        self.assertAlmostEqual(hits[0].cosine, .90)
        self.assertEqual(len(semantic.find("họp", top_k=1).hits), 1)

    def test_encode_only_query_offline(self):
        semantic.find("  ý kiến  ", device="cpu")
        self.assertFalse(self.directory.call_args.kwargs["download"])
        self.load.assert_called_once_with(self.base, "cpu")
        self.encoder.encode_query.assert_called_once_with("ý kiến")
        self.encoder.encode_passages.assert_not_called()

    def test_hybrid_unicode(self):
        q = "PHẢN HỒI"
        self.assertEqual(semantic.find(q).hits[0].path, self.a)
        hit = semantic.find(q, hybrid=True).hits[0]
        self.assertEqual(hit.path, self.b)
        self.assertEqual(hit.lexical, 1.)
        self.assertAlmostEqual(hit.score, .8 * .84 + .2)

    def test_filters_before_limit(self):
        file_id = service.find("B.txt")[0].id
        tags.assign(file_id, ["FPT", "Tuần 3"])
        hit, = semantic.find("ý kiến", ext=["txt", "docx"], tag=["FPT", "tuần 3"], top_k=1).hits
        self.assertEqual(hit.id, file_id)
        self.assertFalse(semantic.find("ý kiến", ext=["md"], tag=["FPT"]).hits)
        self.assertFalse(semantic.find("ý kiến", tag=["FPT", "Khác"]).hits)

    def test_invalid_and_threshold(self):
        for kwargs in ({"top_k": 0}, {"min_score": float("nan")}, {"min_score": 1.1}):
            with self.assertRaises(ValueError):
                semantic.find("Tìm", **kwargs)
        with self.assertRaises(ValueError):
            semantic.find("  ")
        self.load.assert_not_called()
        self.assertFalse(semantic.find("Tìm", min_score=.95).hits)

    def test_changed_and_deleted_hidden(self):
        self.a.write_text("Đã thay đổi", encoding="utf-8")
        sync(self.root, {self.a.name})
        result = semantic.find("ý kiến")
        self.assertEqual(result.pending, 1)
        self.assertEqual([h.path for h in result.hits], [self.b])
        self.b.unlink()
        sync(self.root, {self.b.name})
        with self.assertRaisesRegex(ValueError, "vector build"):
            semantic.find("ý kiến")

    def test_new_root_not_built(self):
        other = self.base / "Other"
        other.mkdir()
        (other / "A.md").write_text("Mới", encoding="utf-8")
        service.index(other)
        with self.assertRaisesRegex(ValueError, "vector build"):
            semantic.find("Mới")
        self.load.assert_not_called()
        self.build()
        self.assertEqual([h.path for h in semantic.find("Mới").hits], [other / "A.md"])

    def test_invalid_query_vector(self):
        for values in ([0.] * 384, [1.], [float("nan")] * 384):
            self.encoder.encode_query.return_value.tolist.return_value = values
            with self.assertRaisesRegex(ValueError, "Vector"):
                semantic.find("họp")

    def test_cli_and_control_characters(self):
        self.b.write_text("Tổng hợp phản hồi\x1b[2J", encoding="utf-8")
        sync(self.root, {self.b.name})
        self.build()
        args = ["smartfile_cli.py", "semantic", "phản hồi", "--hybrid", "--top-k", "1"]
        output = StringIO()
        with patch.object(sys, "argv", args), redirect_stdout(output):
            self.assertEqual(smartfile_cli.main(), 0)
        self.assertIn("B.txt", output.getvalue())
        self.assertIn("Kết hợp", output.getvalue())
        self.assertNotIn("\x1b", output.getvalue())

    def test_cli_missing_model(self):
        self.directory.side_effect = RuntimeError("Thiếu mô hình. Chạy embedding_demo.py --download")
        errors = StringIO()
        with patch.object(sys, "argv", ["smartfile_cli.py", "semantic", "abc"]), redirect_stderr(errors):
            self.assertEqual(smartfile_cli.main(), 2)
        self.assertIn("--download", errors.getvalue())
