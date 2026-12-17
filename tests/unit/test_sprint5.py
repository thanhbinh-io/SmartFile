"""Sprint 5: cô lập cả hai tệp SQLite trong thư mục tạm."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unicodedata
import unittest
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "src"))
from smartfile import service, tags
from smartfile.paths import state_dir
from smartfile.watcher import sync


class TagTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(base / "Local")}))
        self.root = base / "Documents"
        self.a = self.root / "ThucTap" / "Scrum.md"
        self.b = self.root / "OnTap" / "Scrum.md"
        for path in (self.a, self.b):
            path.parent.mkdir(parents=True)
            path.write_text("Thử nghiệm", encoding="utf-8")
        service.index(self.root)
        self.ids = {hit.path: hit.id for hit in service.find("scrum.md")}
        self.first, self.second = self.ids[self.a], self.ids[self.b]

    def test_unicode_idempotent(self):
        tags.create("  Thực   tập  ")
        tags.assign(self.first, ["THỰC TẬP", unicodedata.normalize("NFD", "Thực tập")])
        tags.assign(self.first, ["thực tập"])
        self.assertEqual(tags.list_tags(), [("Thực tập", 1, 0)])
        self.assertEqual(tags.show(self.first)[1], ["Thực tập"])
        self.assertEqual(tags.find(["thuc tap"]), [])

    def test_many_to_many(self):
        tags.assign(self.first, ["FPT", "Agile"])
        tags.assign(self.second, ["Agile"])
        self.assertEqual(len(tags.find(["Agile"])), 2)
        self.assertEqual(tags.find(["FPT", "agile", "Fpt"]), [(self.first, self.a)])
        self.assertEqual(tags.find(["Agile", "không tồn tại"]), [])

    def test_remove_retains_tag_and_file(self):
        tags.assign(self.first, ["A", "B"])
        tags.assign(self.first, ["A"], remove=True)
        self.assertEqual(tags.show(self.first)[1], ["B"])
        self.assertEqual(tags.list_tags(), [("A", 0, 0), ("B", 1, 0)])
        self.assertEqual(self.a.read_text(encoding="utf-8"), "Thử nghiệm")

    def test_delete_confirmation_and_cascade(self):
        tags.assign(self.first, ["FPT", "Thực tập"])
        tags.assign(self.second, ["FPT"])
        with self.assertRaises(ValueError):
            tags.delete("FPT")
        self.assertEqual(tags.delete("FPT", confirm=True), 2)
        self.assertTrue(self.a.exists() and self.b.exists())
        self.assertEqual(tags.show(self.first)[1], ["Thực tập"])
        self.assertEqual(tags.show(self.second)[1], [])

    def test_rename_and_duplicate(self):
        tags.assign(self.first, ["A", "B"])
        with self.assertRaises(ValueError):
            tags.rename("A", "b")
        tags.rename("A", "Tổng hợp")
        self.assertEqual(tags.find(["A"]), [])
        self.assertEqual(tags.find(["Tổng hợp"]), [(self.first, self.a)])

    def test_invalid_batch_is_atomic(self):
        with self.assertRaises(ValueError):
            tags.assign(self.first, ["Hợp lệ", "  "])
        self.assertEqual(tags.list_tags(), [])
        with self.assertRaises(ValueError):
            tags.assign(9999999, ["A"])
        self.assertEqual(tags.list_tags(), [])

    def test_safe_literal(self):
        value = "Bình's 50%_x"
        tags.assign(self.first, [value])
        self.assertEqual(tags.find([value]), [(self.first, self.a)])
        self.assertEqual(tags.find(["' OR 1=1"]), [])

    def test_root_isolation(self):
        tags.assign(self.first, ["Agile"])
        service.index(self.b.parent)
        self.assertEqual(tags.list_tags(), [])
        with self.assertRaises(ValueError):
            tags.assign(self.first, ["Agile"])
        tags.create("Agile")
        self.assertEqual(tags.list_tags(), [("Agile", 0, 0)])
        service.index(self.root)
        self.assertEqual(tags.find(["Agile"]), [(self.first, self.a)])

    def test_after_metadata_rebuild(self):
        tags.assign(self.first, ["FPT"])
        self.assertTrue((state_dir() / "tags.sqlite3").exists())
        (state_dir() / "index.sqlite3").unlink()
        (self.root / "A.txt").touch()
        service.index(self.root)
        new_id = service.find("ThucTap")[0].id
        self.assertNotEqual(new_id, self.first)
        self.assertEqual(tags.show(new_id)[1], ["FPT"])
        self.assertFalse(tags.show(self.first)[1])

    def test_file_modified_and_rescanned(self):
        tags.assign(self.first, ["Học"])
        self.a.write_text("Mới", encoding="utf-8")
        sync(self.root, {"ThucTap/Scrum.md"})
        service.index(self.root)
        self.assertEqual(tags.show(self.first)[1], ["Học"])

    def test_rebind_missing_after_rename(self):
        tags.assign(self.first, ["A", "B"])
        old = "ThucTap/Scrum.md"
        with self.assertRaises(ValueError):
            tags.rebind(old, self.second)
        new = self.a.rename(self.a.with_name("Sprint.md"))
        sync(self.root, {old, "ThucTap/Sprint.md"})
        self.assertFalse(tags.find(["A"]))
        self.assertEqual(tags.missing(), [(old, "A"), (old, "B")])
        hit = service.find("Sprint.md")[0]
        tags.assign(hit.id, ["A", "C"])
        self.assertEqual(tags.rebind(r"ThucTap\Scrum.md", hit.id), (new, ["A", "B", "C"]))
        self.assertFalse(tags.missing())

    def test_cli_persistence(self):
        def run(*args, status=0):
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(PROJECT / "scripts/smartfile_cli.py"),
                 "tag", *args], capture_output=True, text=True, encoding="utf-8", timeout=15)
            self.assertEqual(result.returncode, status, result.stderr)
            return result.stdout
        run("create", "Thực tập")
        run("add", str(self.first), "Thực tập", "FPT")
        self.assertIn("Tệp: 1", run("list"))
        self.assertIn("Thực tập", run("show", str(self.first)))
        self.assertIn(str(self.a), run("find", "FPT", "thực tập"))
        run("remove", str(self.first), "FPT")
        run("rename", "Thực tập", "Đi làm")
        run("delete", "Đi làm", status=2)
        run("delete", "Đi làm", "--yes")
        self.assertIn("Kết quả: 0", run("find", "Đi làm"))
