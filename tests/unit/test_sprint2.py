"""Kiểm thử US-03, US-07 và US-08 trên chỉ mục tạm."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unicodedata
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from smartfile import service, repository


class ContentSearch(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root = base / "docs"
        self.root.mkdir()
        self.app = base / "AppData"
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.app)}))
        self.note = self.root / "GhiChu.txt"
        self.note.write_text("Tổng kết tuần thực tập.", encoding="utf-8")
        self.md = self.root / "Scrum.MD"
        self.md.write_text("Nhóm áp dụng Agile và ghi nhận phản hồi.", encoding="utf-8-sig")

    def test_ranking_and_unique_hits(self):
        named = self.root / "Agile.md"
        named.write_text("Agile", encoding="utf-8")
        sub = self.root / "Agile"
        sub.mkdir()
        (sub / "Other.txt").touch()
        service.index(self.root)
        hits = service.find("AGILE")
        self.assertEqual([h.kind for h in hits], ["name", "path", "content"])
        self.assertEqual(hits[0].snippet, "Agile")
        self.assertIn("áp dụng Agile", hits[-1].snippet)
        self.assertNotIn("\ufeff", hits[-1].snippet)

    def test_unicode_snippet(self):
        text = "ß" * 150 + " ĐÁNH GIÁ tuần thực tập " + "x" * 200
        self.note.write_text(unicodedata.normalize("NFD", text), encoding="utf-8")
        service.index(self.root)
        result, = service.find("đánh giá TUẦN")
        self.assertIn("ĐÁNH GIÁ tuần", result.snippet)
        self.assertLess(len(result.snippet), 140)
        self.assertEqual(service.find("danh gia"), [])

    def test_preview_and_unsupported(self):
        (self.root / "sample.pdf").write_bytes(b"not-indexed")
        with patch("smartfile.service.read_content", side_effect=AssertionError):
            service.index(self.root, preview=True)
        self.assertFalse(self.app.exists())
        service.index(self.root)
        self.assertEqual(service.find("not-indexed"), [])
        self.assertFalse(service.find(".pdf")[0].read_error)

    def test_rescan_after_offline_changes(self):
        service.index(self.root)
        self.note.write_text("Nội dung mới", encoding="utf-8")
        self.md.unlink()
        (self.root / "extra.txt").write_text("Nội dung mới", encoding="utf-8")
        service.index(self.root)
        service.index(self.root)
        self.assertEqual(service.find("thực tập"), [])
        self.assertEqual(service.find("Agile"), [])
        self.assertEqual(len(service.find("nội dung mới")), 2)

    def test_unreadable_then_recover(self):
        service.index(self.root)
        original = service.find("thực tập")[0].id
        self.note.write_bytes(b"\xff\xfe\xff")
        report = service.index(self.root)
        self.assertEqual(list(report.errors), ["GhiChu.txt"])
        self.assertTrue(service.find("ghichu")[0].read_error)
        self.assertEqual(service.find("thực tập"), [])
        self.assertEqual(len(service.find("Agile")), 1)
        self.note.write_text("đọc được", encoding="utf-8")
        service.index(self.root)
        self.assertEqual(service.find("đọc được")[0].id, original)
        self.assertFalse(service.find("ghichu")[0].read_error)

    def test_locked_file(self):
        service.index(self.root)
        real_open = Path.open
        def locked(p, *args, **kwargs):
            if p == self.note:
                raise PermissionError("locked")
            return real_open(p, *args, **kwargs)
        with patch.object(Path, "open", locked):
            report = service.index(self.root)
        self.assertEqual(len(report.errors), 1)
        self.assertEqual(service.find("thực tập"), [])
        self.assertTrue(service.find("GhiChu")[0].read_error)

    def test_body_literals_and_terminal(self):
        self.note.write_text("100%_done\x1b[0m C:\\tmp", encoding="utf-8")
        service.index(self.root)
        self.assertEqual(service.find("C:/tmp"), [])
        self.assertEqual(len(service.find(r"C:\tmp")), 1)
        self.assertNotIn("\x1b", service.find("%_")[0].snippet)

    def test_metadata_only_record_refresh(self):
        service.index(self.root)
        with repository.connect() as db:
            db.execute("UPDATE files SET read_state='metadata',body=NULL,body_key=NULL")
        before = service.find("Scrum")[0].id
        self.assertEqual(service.find("agile"), [])
        service.index(self.root)
        self.assertEqual(service.find("agile")[0].id, before)

    def test_root_scope_and_empty_file(self):
        self.note.touch()
        empty = self.root / "empty.txt"
        empty.touch()
        service.index(self.root)
        self.assertFalse(service.find("empty")[0].read_error)
        sub = self.root / "sub"
        sub.mkdir()
        service.index(sub)
        self.assertEqual(service.find("thực tập"), [])
