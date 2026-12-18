"""Kiểm thử độc lập bằng tokenizer giả và SQLite tạm, không cần GPU hay mạng."""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / "src"), str(PROJECT / "scripts")]
from smartfile import repository, service, vector_store as store
from smartfile.embeddings import chunking
from smartfile.watcher import sync
import smartfile_cli


class FakeEncoder:
    def __init__(self):
        self.seen = []

    @staticmethod
    def tokenizer(text, **kwargs):
        return {"input_ids": range(len(text) + 2)}

    def encode_passages(self, texts):
        self.seen.extend(texts)
        return SimpleNamespace(tolist=lambda: [[1.] + [0.] * 383 for _ in texts])


class VectorTests(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(base / "app")}))
        self.root = base / "Tài liệu"
        self.root.mkdir()
        self.file = self.root / "Họp.md"
        self.file.write_text("Dự án 📝\n\nPhản hồi", encoding="utf-8")
        self.encoder = FakeEncoder()
        self.load = self.enterContext(patch.object(store, "_load", return_value=self.encoder))

    def scan(self):
        self.assertFalse(service.index(self.root).errors)

    def test_chunk_boundaries(self):
        for text in ("không có gì " * 400, "A" * 3000, "A" + " " * 5000 + "B"):
            chunks = list(chunking.split(text, self.encoder.tokenizer))
            self.assertTrue(chunks)
            end = 0
            for c in chunks:
                self.assertFalse(text[end:c.start].strip())
                self.assertLessEqual(c.tokens, 256)
                self.assertTrue(text[c.start:c.end].strip())
                self.assertGreater(c.end, end)
                end = c.end
            self.assertFalse(text[end:].strip())

    def test_storage_and_reuse_without_loading_model(self):
        self.scan()
        self.assertEqual(store.status(), (self.root, 1, 1, 0))
        self.assertEqual(store.build().encoded, 2)
        self.assertEqual(store.status(), (self.root, 1, 0, 2))
        rows = list(store.passages())
        self.assertEqual([r[4] for r in rows], ["Dự án 📝", "Phản hồi"])
        self.assertEqual(len(rows[0][5]), 384)
        self.scan()
        self.load.reset_mock()
        report = store.build()
        self.assertEqual((report.encoded, report.reused, report.unchanged), (0, 2, 1))
        self.load.assert_not_called()

    def test_watch_invalidates_and_reuses_matching_chunk(self):
        self.scan()
        store.build()
        self.file.write_text("Nội dung mới\n\nPhản hồi", encoding="utf-8")
        sync(self.root, {self.file.name})
        self.assertEqual(list(store.passages()), [])
        self.assertEqual(store.status()[2:], (1, 0))
        report = store.build()
        self.assertEqual((report.encoded, report.reused), (1, 1))
        self.assertEqual(self.encoder.seen[-1], "Nội dung mới")
        self.assertEqual([r[4] for r in store.passages()], ["Nội dung mới", "Phản hồi"])
        self.assertEqual(service.find("phản hồi")[0].id, next(store.passages())[0])

    def test_deleted_and_unreadable(self):
        self.scan()
        store.build()
        self.file.write_bytes(b"\xff")
        self.assertTrue(sync(self.root, {self.file.name}).errors)
        self.assertEqual(store.status()[1:], (0, 0, 0))
        with repository.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM vector_chunks").fetchone()[0], 0)
        self.file.write_text("Đọc lại", encoding="utf-8")
        self.scan()
        self.assertEqual(store.build().encoded, 1)
        self.file.unlink()
        self.scan()
        with repository.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM vector_chunks").fetchone()[0], 0)

    def test_scope_and_version(self):
        self.scan()
        store.build()
        old = next(store.passages())[0]
        other = self.root.parent / "Khác"
        other.mkdir()
        service.index(other)
        self.assertEqual(store.status(), (other, 0, 0, 0))
        self.assertFalse(list(store.passages(old)))
        self.scan()
        self.assertEqual(store.build().encoded, 0)
        with patch.object(store, "PROFILE", "v2"):
            self.assertFalse(list(store.passages()))
            self.assertEqual(store.build().encoded, 2)

    def test_empty_metadata_and_duplicates(self):
        self.file.write_text(" \n\t", encoding="utf-8")
        (self.root / "t.bin").write_bytes(b"abc")
        self.scan()
        self.assertEqual(store.build().encoded, 0)
        self.assertEqual(store.status()[1:], (1, 0, 0))
        self.load.assert_not_called()
        self.file.write_text("giống\n\ngiống", encoding="utf-8")
        self.scan()
        report = store.build()
        self.assertEqual((report.encoded, report.reused), (1, 1))
        self.assertEqual(len(list(store.passages())), 2)

    def test_change_while_encoding(self):
        self.scan()
        def change(texts):
            self.file.write_text("Đã đổi", encoding="utf-8")
            self.scan()
            return FakeEncoder().encode_passages(texts)
        self.encoder.encode_passages = change
        with self.assertRaises(RuntimeError):
            store.build()
        self.assertFalse(list(store.passages()))

    def test_failed_rebuild_rolls_back(self):
        self.scan()
        store.build()
        with repository.connect() as db:
            db.execute("""CREATE TRIGGER reject_second BEFORE INSERT ON vector_chunks
                        WHEN NEW.ordinal=2 BEGIN SELECT RAISE(ABORT, 'test'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            store.build(rebuild=True)
        self.assertEqual(len(list(store.passages())), 2)

    def test_invalid_vector(self):
        self.scan()
        for vec in ([0.], [float("nan")] * 384, [0.] * 384):
            self.encoder.encode_passages = lambda texts: SimpleNamespace(tolist=lambda: [vec] * len(texts))
            with self.assertRaises(ValueError):
                store.build()
            self.assertFalse(list(store.passages()))

    def test_cli(self):
        self.scan()
        file_id = service.find("Họp")[0].id
        out = StringIO()
        with redirect_stdout(out):
            for args in (["status"], ["build", "--device", "cpu"], ["show", str(file_id)]):
                with patch.object(sys, "argv", ["smartfile_cli.py", "vector", *args]):
                    self.assertEqual(smartfile_cli.main(), 0)
        self.assertIn("384 chiều", out.getvalue())
        self.load.assert_called_once_with("cpu")
