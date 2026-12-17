"""Sprint 6: kiểm tra bộ lọc bằng SQLite tạm, tách khỏi nhãn của người dùng."""
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "src"))
from smartfile import service, tags
from smartfile.filters import parse_size


class AdvancedSearchTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.base / "app")}))
        self.root = self.base / "docs"
        self.root.mkdir()
        self.a = self.root / "BaoCao.PDF"
        self.b = self.root / "BienBan.docx"
        self.c = self.root / "Agile.md"
        self.empty = self.root / "empty.txt"
        fixture = PROJECT / "tests" / "fixtures" / "sprint4"
        shutil.copyfile(fixture / "BaoCao.pdf", self.a)
        shutil.copyfile(fixture / "BienBan.docx", self.b)
        self.c.write_text("Họp Agile và phản hồi.", encoding="utf-8")
        self.empty.touch()
        for file, ts in [
            (self.c, datetime(2026, 12, 16, 23, 59, 59)),
            (self.a, datetime(2026, 12, 17)),
            (self.b, datetime(2026, 12, 17, 23, 59, 59)),
            (self.empty, datetime(2026, 12, 18)),
        ]:
            os.utime(file, (ts.timestamp(), ts.timestamp()))
        service.index(self.root)
        self.ids = {h.path: h.id for h in service.find(".")}
        tags.assign(self.ids[self.a], ["FPT", "Tuần 3"])
        tags.assign(self.ids[self.b], ["FPT", "Họp nhóm"])

    def paths(self, *args, **kwargs):
        return [hit.path for hit in service.find(*args, **kwargs)]

    def test_filters_and_content(self):
        hit, = service.find("PHẢN HỒI", ext=".pDf", tag="fpt")
        self.assertEqual(hit.path, self.a)
        self.assertIn("phản hồi", hit.snippet)
        self.assertEqual(self.paths("Agile", ext="pdf", tag="FPT"), [])
        self.assertFalse(self.paths("Agile", ext="md", tag="FPT"))

    def test_extensions_or_tags_and(self):
        self.assertEqual(self.paths(ext=["pdf", "DOCX"], tag="FPT"), [self.a, self.b])
        self.assertEqual(self.paths(tag=["fpt", "FPT", " TUẦN  3 "]), [self.a])
        self.assertEqual(self.paths(tag=["Tuần 3", "Họp nhóm"]), [])

    def test_size(self):
        size = self.a.stat().st_size
        self.assertEqual(self.paths(min_size=size, max_size=size), [self.a])
        self.assertEqual(self.paths(max_size=0), [self.empty])
        self.assertEqual(parse_size("1.5KB"), 1500)
        self.assertEqual(parse_size("1.5KiB"), 1536)
        self.assertEqual(self.paths(min_size="1KB", max_size="1MiB"), [self.a, self.b])

    def test_dates_inclusive(self):
        self.assertEqual(self.paths(from_date="2026-12-17", to_date="2026-12-17"),
                         [self.a, self.b])
        self.assertEqual(self.paths(to_date="2026-12-16"), [self.c])
        self.assertEqual(self.paths(from_date="2026-12-18"), [self.empty])

    def test_sort_and_limit_after_filter(self):
        self.assertEqual(self.paths(tag="FPT", sort="modified", desc=True, limit=1), [self.b])
        self.assertEqual(self.paths(tag="FPT", sort="name"), [self.a, self.b])
        self.assertEqual(self.paths("phản hồi", sort="size"), [self.c, self.a, self.b])
        self.assertEqual(self.paths(ext="pdf", sort="size", limit=1), [self.a])

    def test_invalid_arguments(self):
        for opts in [dict(ext="*.pdf"), dict(min_size="-1"), dict(max_size="ABC"),
                     dict(min_size=20, max_size=10), dict(min_size="0.1B"),
                     dict(from_date="2026-02-30"), dict(to_date="17-12-2026"),
                     dict(from_date="2026-12-18", to_date="2026-12-17"),
                     dict(tag="   "), dict(limit=0), dict(sort="unknown")]:
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                service.find("phản hồi", **opts)

    def test_tag_root_isolation(self):
        second = self.base / "second"
        second.mkdir()
        shutil.copyfile(self.a, second / self.a.name)
        service.index(second)
        self.assertEqual(self.paths("phản hồi", ext="pdf", tag="FPT"), [])
        self.assertEqual(len(service.find("phản hồi", ext="pdf")), 1)

    def test_tag_database_not_created_on_search(self):
        tag_file = self.base / "app" / "SmartFile" / "tags.sqlite3"
        tag_file.unlink()
        self.assertEqual(self.paths(tag="FPT"), [])
        self.assertFalse(tag_file.exists())
        self.assertEqual(self.paths(ext="pdf"), [self.a])

    def test_tag_literal(self):
        value = "X' OR 1=1 --"
        self.assertFalse(self.paths(tag=value))
        tags.assign(self.ids[self.c], [value])
        self.assertEqual(self.paths("Agile", tag=value), [self.c])

    def test_exact_extension(self):
        (self.root / "more.pdf.txt").touch()
        (self.root / "pdf").touch()
        (self.root / ".pdf").touch()
        service.index(self.root)
        self.assertEqual(self.paths(ext="pdf"), [self.a])

    def test_cli(self):
        def run(*args, status=0):
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(PROJECT / "scripts/smartfile_cli.py"),
                 "search", *args], capture_output=True, text=True, encoding="utf-8", timeout=15)
            self.assertEqual(result.returncode, status, result.stderr)
            return result.stdout

        self.assertIn("Kết quả: 0", run("Agile", "--ext", "pdf", "--tag", "FPT"))
        text = run("phản hồi", "--ext", "pdf", "--tag", "FPT", "--details")
        self.assertIn(self.a.name, text)
        self.assertIn("2026-12-17", text)
        self.assertIn("Kết quả: 1", text)
        self.assertIn("Kết quả: 1", run("--tag", "FPT", "--tag", "Tuần 3"))
        run("--limit", "0", status=2)
        run(status=2)
