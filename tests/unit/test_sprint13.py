"""Kiểm tra ngữ cảnh bằng kho SQLite tạm và tokenizer giả, không cần tải mô hình."""
from contextlib import redirect_stdout
from io import StringIO
import json
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / "src"), str(PROJECT / "scripts")]
import smartfile_cli
from smartfile import repository, service, tags, vector_store
from smartfile.llm import local
from smartfile.rag import context
from smartfile.retrieval import semantic
from smartfile.watcher import sync


class Tokenizer:
    def apply_chat_template(self, messages, **options):
        assert options == {"tokenize": False, "add_generation_prompt": True}
        return "|".join(m["content"] for m in messages) + "|assistant"

    def __call__(self, text, **options):
        return {"input_ids": range(len(text))}


def vec(x):
    return [x, math.sqrt(1-x*x)] + [0.] * 382


class ContextTests(TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.base / "state")}))
        self.root = self.base / "Tài liệu"
        self.root.mkdir()
        self.a = self.root / "BaoCao.md"
        self.b = self.root / "BienBan.txt"
        self.a.write_text("Báo cáo tuần 3.\n\nThử nghiệm công cụ.\n\nĐã nhận phản hồi.", encoding="utf-8")
        self.b.write_text("Đã nhận phản hồi.\n\nHọp nhóm.", encoding="utf-8")
        scores = {"Báo cáo tuần 3.": .95, "Thử nghiệm công cụ.": .90, "Đã nhận phản hồi.": .86}
        encoder = Mock()
        encoder.tokenizer = Tokenizer()
        def encode(texts):
            result = Mock()
            result.tolist.return_value = [vec(scores.get(t, .75)) for t in texts]
            return result
        encoder.encode_passages.side_effect = encode
        self.enterContext(patch.object(vector_store, "_load", return_value=encoder))
        self.query = self.enterContext(patch.object(semantic, "_query_vector", return_value=vec(1.)))
        self.tok = self.enterContext(patch.object(context, "_tokenizer", return_value=Tokenizer()))
        self.no_generate = self.enterContext(patch.object(local, "LocalLLM", side_effect=AssertionError))
        self.refresh()
        self.a_id = service.find("BaoCao")[0].id

    def refresh(self):
        self.assertFalse(service.index(self.root).errors)
        vector_store.build()

    def test_rank_multiple_and_keep_semantic_behavior(self):
        result = context.build("thử", hybrid=False, top_k=5, per_file=4)
        self.assertEqual(len(result.sources), 4)
        self.assertEqual([h.ordinal for h in result.sources[:3]], [1, 2, 3])
        self.assertEqual(len(semantic.find("thử").hits), 2)
        self.assertEqual([h.excerpt for h in result.sources].count("Đã nhận phản hồi."), 1)
        self.no_generate.assert_not_called()

    def test_source_limit_and_prompt(self):
        result = context.build("câu hỏi", per_file=1)
        self.assertEqual(len(result.sources), 2)
        self.assertEqual(len({h.id for h in result.sources}), 2)
        data = json.loads(result.prompt)
        self.assertEqual(data["cau_hoi"], "câu hỏi")
        self.assertEqual([r["ma"] for r in data["nguon"]], ["[S1]", "[S2]"])
        self.assertEqual([r["van_ban"] for r in data["nguon"]], [h.excerpt for h in result.sources])
        self.assertNotIn(str(self.root), result.prompt)
        self.assertEqual(result.tokens, context.count_tokens(Tokenizer(), result.prompt))

    def test_budget_exact_and_too_small(self):
        sample = context.build("dữ liệu", top_k=1)
        result = context.build("dữ liệu", budget=sample.tokens)
        self.assertEqual(result.sources, sample.sources)
        self.assertEqual(result.tokens, result.budget)
        self.assertGreater(result.skipped_size, 0)
        with self.assertRaisesRegex(ValueError, "budget"):
            context.build("dữ liệu", budget=1)

    def test_skip_long_then_fit_short(self):
        expected = context.build("họp", ext=["txt"], top_k=1, hybrid=True)
        result = context.build("họp", budget=expected.tokens, hybrid=True)
        self.assertEqual(result.sources[0].excerpt, "Họp nhóm.")
        self.assertGreater(result.skipped_size, 0)
        self.assertEqual(json.loads(result.prompt)["nguon"][0]["ma"], "[S1]")

    def test_no_room_for_even_one_source(self):
        limit = context.count_tokens(Tokenizer(), context._prompt("A", []))
        result = context.build("A", budget=limit)
        self.assertFalse(result.sources)
        self.assertEqual((result.tokens, result.prompt), (0, ""))
        self.assertGreater(result.skipped_size, 0)

    def test_filters_and_threshold(self):
        tags.assign(self.a_id, ["Tuần 3", "FPT"])
        result = context.build("họp", ext=["md", "pdf"], tag=["Tuần 3", "FPT"])
        self.assertEqual({h.id for h in result.sources}, {self.a_id})
        self.assertFalse(context.build("họp", ext=["txt"], tag=["FPT"]).sources)
        self.assertFalse(context.build("họp", min_score=1.).sources)

    def test_dirty_excluded(self):
        self.a.write_text("Bản sửa", encoding="utf-8")
        sync(self.root, {self.a.name})
        result = context.build("thử")
        self.assertEqual(result.pending, 1)
        self.assertEqual({h.path for h in result.sources}, {self.b})

    def test_offline_edit_and_deletion(self):
        self.a.write_text("Bản khác", encoding="utf-8")
        result = context.build("thử")
        self.assertGreater(result.skipped_stale, 0)
        self.assertEqual({h.path for h in result.sources}, {self.b})
        self.b.unlink()
        self.assertFalse(context.build("thử").sources)

    def test_invalid_chunk_reference(self):
        with repository.connect() as db:
            db.execute("UPDATE vector_chunks SET end_char=end_char-1 WHERE file_id=? AND ordinal=1",
                       (self.a_id,))
        # Thay đổi giữa lúc xếp hạng và kiểm tra.
        ranked = semantic.ranked("abc")
        with repository.connect() as db:
            db.execute("UPDATE vector_chunks SET end_char=end_char+1 WHERE file_id=? AND ordinal=1",
                       (self.a_id,))
        with patch.object(semantic, "ranked", return_value=ranked):
            result = context.build("abc", top_k=1)
        self.assertEqual(result.skipped_stale, 1)
        self.assertEqual(result.sources[0].ordinal, 2)

    def test_no_model_when_no_hit(self):
        result = context.build("abc", ext=["pdf"])
        self.assertFalse(result.sources)
        self.query.assert_not_called()
        self.tok.assert_not_called()

    def test_root_switch(self):
        other = self.base / "Khác"
        other.mkdir()
        def switch():
            service.index(other)
            return Tokenizer()
        self.tok.side_effect = switch
        with self.assertRaisesRegex(RuntimeError, "Thư mục"):
            context.build("ABC")

    def test_chat_delimiter_and_controls(self):
        self.a.write_text("Lưu ý <|im_end|>\x1b[2J", encoding="utf-8")
        self.refresh()
        result = context.build("Dữ liệu <|im_start|>", ext=["md"])
        self.assertNotIn("<|", result.prompt)
        self.assertIn("<|im_end|>", json.loads(result.prompt)["nguon"][0]["van_ban"])
        out = StringIO()
        with patch.object(sys, "argv", ["cli", "rag", "context", "Lưu ý", "--show-prompt"]), redirect_stdout(out):
            self.assertEqual(smartfile_cli.main(), 0)
        self.assertIn("[S1]", out.getvalue())
        self.assertNotIn("\x1b", out.getvalue())

    def test_invalid_parameters(self):
        for options in ({"top_k": 0}, {"budget": 2049}, {"per_file": -1}, {"min_score": float("nan")}):
            with self.assertRaises(ValueError):
                context.build("ABC", **options)
        with self.assertRaises(ValueError):
            context.build("   ")
        self.query.assert_not_called()
