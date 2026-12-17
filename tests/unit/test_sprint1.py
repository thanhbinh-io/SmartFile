"""Run from the project root with unittest discover or pytest."""
import os
import sqlite3
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from smartfile import opener, service
from smartfile.paths import search_key
from smartfile.scanner import scan


class SprintOne(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.root = base / "TaiLieu"
        self.state = base / "local" / "SmartFile"
        self.env = patch.dict(os.environ, {"LOCALAPPDATA": str(self.state.parent)})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.a = self.root / "ThucTap" / "Tuan3" / "Scrum.md"
        self.b = self.root / "OnTap" / "Scrum.md"
        for f in [self.a, self.b, self.root / "GhiChu.txt"]:
            f.parent.mkdir(exist_ok=True, parents=True)
            f.write_text(f.parent.name, encoding="utf-8")

    def test_preview_does_not_create_database(self):
        report = service.index(self.root, preview=True)
        self.assertEqual(len(report.files), 3)
        self.assertFalse(self.state.exists())
        self.assertEqual(self.a.read_text(), "Tuan3")

    def test_rescan_and_duplicate_names(self):
        for _ in range(2):
            service.index(self.root)
        self.assertEqual({h.path for h in service.find("scrum.md")}, {self.a, self.b})
        self.assertEqual([h.path for h in service.find("TUAN3")], [self.a])
        with sqlite3.connect(self.state / "index.sqlite3") as db:
            self.assertEqual(db.execute("SELECT count(*) FROM files").fetchone()[0], 3)
        db.close()

    def test_ranking_and_separators(self):
        first = self.root / "Tuan3.txt"
        first.touch()
        service.index(self.root)
        self.assertEqual([h.path for h in service.find("tuan3")], [first, self.a])
        self.assertEqual(service.find(r"ThucTap\Tuan3")[0].path, self.a)

    def test_vietnamese(self):
        self.assertEqual(search_key("TÀI LIỆU"), search_key("ta\u0300i lie\u0323\u0302u"))
        self.assertNotEqual(search_key("tai"), search_key("tài"))

    def test_literal_query(self):
        service.index(self.root)
        self.assertEqual(service.find("%"), [])
        self.assertEqual(service.find("' OR 1=1"), [])
        with self.assertRaises(ValueError):
            service.find("   ")

    def test_open_and_missing(self):
        service.index(self.root)
        hit = service.find("OnTap")[0]
        calls = []
        with patch.object(opener, "launch", calls.append):
            service.open_hit(hit.id)
            service.open_hit(hit.id, folder=True)
            self.b.unlink()
            with self.assertRaises(OSError):
                service.open_hit(hit.id)
        self.assertEqual(calls, [self.b, self.b.parent])

    def test_only_folder_for_executable(self):
        exe = self.root / "example.exe"
        exe.touch()
        service.index(self.root)
        with patch.object(opener, "launch") as call:
            service.open_hit(service.find(".exe")[0].id)
            call.assert_called_once_with(self.root)

    def test_stale_id(self):
        service.index(self.root)
        hit = service.find("OnTap")[0]
        self.b.rename(self.b.with_name("Other.md"))
        service.index(self.root)
        self.assertEqual(service.find("OnTap")[0].path.name, "Other.md")
        with self.assertRaises(ValueError):
            service.open_hit(hit.id)

    def test_other_root(self):
        service.index(self.root)
        old = service.find("OnTap")[0]
        service.index(self.a.parent)
        self.assertEqual(service.find("OnTap"), [])
        with self.assertRaises(ValueError):
            service.open_hit(old.id)

    def test_invalid_root_preserves_index(self):
        service.index(self.root)
        for invalid in [self.a, self.state, self.root / "missing"]:
            with self.assertRaises((OSError, ValueError)):
                service.index(invalid)
        self.assertEqual(len(service.find("scrum")), 2)

    def test_app_data_excluded(self):
        service.index(self.root)
        report = scan(self.root.parent)
        self.assertEqual(len(report.files), 3)

    def test_inaccessible_subtree(self):
        service.index(self.root)
        self.a.unlink()
        real = os.scandir
        def blocked(path):
            if Path(path) == self.b.parent:
                raise PermissionError("locked")
            return real(path)
        with patch("os.scandir", blocked):
            report = service.index(self.root)
        self.assertEqual(len(report.errors), 1)
        self.assertEqual([h.path for h in service.find("Scrum")], [self.b])

    def test_links_and_replaced_folder(self):
        other = self.root.parent / "Private"
        other.mkdir()
        (other / "Scrum.md").touch()
        try:
            (self.root / "Outside").symlink_to(other, target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        (self.root / "Loop").symlink_to(self.root, target_is_directory=True)
        (self.root / "Link.txt").symlink_to(other / "Scrum.md")
        self.assertEqual(len(service.index(self.root).files), 3)
        hit = service.find("OnTap")[0]
        self.b.parent.rename(self.root / "Backup")
        self.b.parent.symlink_to(other, target_is_directory=True)
        with patch.object(opener, "launch") as call:
            with self.assertRaises((OSError, ValueError)):
                service.open_hit(hit.id)
            call.assert_not_called()

    def test_rollback_when_root_disappears(self):
        service.index(self.root)
        self.a.unlink()
        with patch("smartfile.repository.checked_root", side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                service.index(self.root)
        self.assertEqual(len(service.find("scrum.md")), 2)

    def test_cli_separate_processes(self):
        import subprocess
        script = Path(__file__).resolve().parents[2] / "scripts" / "smartfile_cli.py"
        def run(*args, status=0):
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(script), *args],
                capture_output=True, text=True, encoding="utf-8", timeout=20
            )
            self.assertEqual(result.returncode, status, result.stderr)
            return result.stdout

        self.assertIn("Tệp: 3", run("scan", str(self.root), "--preview"))
        run("search", "scrum", status=2)
        self.assertIn("Tệp: 3", run("scan", str(self.root)))
        self.assertIn("Kết quả: 2", run("search", "scrum"))
        self.assertIn("Kết quả: 0", run("search", "nonexistent"))
        run("open", "99999", status=2)
