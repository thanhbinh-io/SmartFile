from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
import os
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from smartfile import folders, service, moves
from smartfile.gui import management as mg, workspace as ws


class DesktopUpgrade(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(base / "state")))
        self.root = base / "Mẫu"
        self.root.mkdir()
        (self.root / "Ghi chú.txt").write_bytes(b"123")
        (self.root / "A.md").write_bytes(b"AB")
        (self.root / "B.TXT").write_bytes(b"B")
        service.index(self.root)
        self.hit = service.find("Ghi chú.txt")[0]

    def search(self, collection, query=""):
        return mg.search(query, "Tất cả tệp", "Liên quan", "Từ khóa", {}, collection=collection).hits

    def test_stats(self):
        d = ws.stats(self.root)
        self.assertEqual((d.count, d.readable, d.size, d.favorites), (3, 3, 6, 0))
        self.assertEqual(d.formats, (("TXT", 2), ("MD", 1)))

    def test_formats_other(self):
        for n in ["z", "a.zip", "b.jpg", "c.css", "d.xml", "e.sql"]:
            (self.root / n).touch()
        service.index(self.root)
        d = ws.stats(self.root)
        self.assertEqual(sum(c for k, c in d.formats), 9)
        self.assertEqual(len(d.formats), 5)

    def test_empty(self):
        other = self.root / "empty"
        other.mkdir()
        service.index(other)
        self.assertEqual(ws.stats(other), ws.Stats(0, 0, 0, 0, (), ()))

    def test_full_index(self):
        for n in range(203):
            (self.root / f"{n:03}.txt").touch()
        service.index(self.root)
        ws.mark(self.root, self.hit)
        self.assertEqual(ws.stats(self.root).count, 206)
        self.assertEqual(self.search("stars")[0].id, self.hit.id)

    def test_remove_favorite(self):
        self.assertTrue(ws.mark(self.root, self.hit))
        self.assertFalse(ws.mark(self.root, self.hit))
        self.assertEqual(self.search("stars"), [])

    def test_deleted_not_reused(self):
        ws.mark(self.root, self.hit)
        self.hit.path.unlink()
        service.index(self.root)
        self.hit.path.touch()
        service.index(self.root)
        self.assertFalse(ws.lists(self.root)[0])
        with self.assertRaises(ValueError):
            ws.mark(self.root, self.hit)

    def test_move_and_undo(self):
        (self.root / "Kho").mkdir()
        folders.save(self.root, {"Kho": ""}, {})
        ws.mark(self.root, self.hit)
        ws.note_open(self.root, self.hit)
        moves.apply(moves.prepare(self.root, self.hit, "Kho", "Năm.txt"))
        self.assertEqual(self.search("stars")[0].path.name, "Năm.txt")
        self.assertEqual(self.search("recent")[0].path.name, "Năm.txt")
        moves.apply(moves.reverse(self.root, moves.history(self.root)))
        self.assertEqual(self.search("stars")[0].path, self.hit.path)

    def test_recent_order(self):
        a = service.find("A.md")[0]
        with patch.object(ws.time, "time_ns", side_effect=[1, 2, 3]):
            for f in (a, self.hit, a):
                ws.note_open(self.root, f)
        self.assertEqual([r.id for r in self.search("recent")], [a.id, self.hit.id])

    def test_recent_cap(self):
        for i in range(55):
            (self.root / f"doc{i}.txt").touch()
        service.index(self.root)
        for hit in service.find("doc"):
            ws.note_open(self.root, hit)
        self.assertEqual(len(self.search("recent")), 50)

    def test_root_scope(self):
        ws.remember(self.root, "x", "Từ khóa")
        ws.mark(self.root, self.hit)
        other = self.root.parent / "Khác"
        other.mkdir()
        service.index(other)
        self.assertFalse(ws.history(other))
        self.assertFalse(ws.lists(other)[0])
        with self.assertRaises(ValueError):
            ws.quick(self.root, "A")
        service.index(self.root)
        self.assertTrue(ws.lists(self.root)[0])

    def test_search_history(self):
        for i in range(35):
            ws.remember(self.root, str(i), "Từ khóa")
        ws.remember(self.root, " 12 ", "Từ khóa")
        ws.remember(self.root, "  ", "Từ khóa")
        rows = ws.history(self.root)
        self.assertEqual(len(rows), 30)
        self.assertEqual(rows[0], ("12", "Từ khóa"))
        self.assertEqual(len(set(rows)), 30)

    def test_privacy(self):
        ws.settings(ws.Preferences(remember=False))
        ws.remember(self.root, "private", "Kết hợp")
        ws.note_open(self.root, self.hit)
        self.assertEqual(ws.history(self.root), [])
        self.assertEqual(self.search("recent"), [])

    def test_forget(self):
        ws.mark(self.root, self.hit)
        ws.note_open(self.root, self.hit)
        ws.remember(self.root, "x", "Từ khóa")
        ws.forget(self.root)
        self.assertFalse(ws.lists(self.root)[1])
        self.assertFalse(ws.history(self.root))
        self.assertTrue(ws.lists(self.root)[0])

    def test_quick(self):
        self.assertEqual(ws.quick(self.root, "GHI CHÚ"), [(self.hit.id, self.hit.path.name)])
        self.assertEqual(ws.quick(self.root, "%"), [])

    def test_settings(self):
        self.assertEqual(ws.settings(), ws.Preferences())
        prefs = ws.Preferences(True, "cpu", False, False)
        ws.settings(prefs)
        self.assertEqual(ws.settings(), prefs)
        with self.assertRaises(ValueError):
            ws.settings(ws.Preferences(device="bad"))
        self.assertEqual(ws.settings(), prefs)

    def test_device(self):
        result = SimpleNamespace(root=self.root, pending=0, hits=[])
        with patch.object(mg.semantic, "find", return_value=result) as call:
            mg.search("ABC", "Tất cả tệp", "Liên quan", "Kết hợp", {}, "cpu")
            self.assertEqual(call.call_args.kwargs["device"], "cpu")
        with patch.object(
            mg.vector_store, "build", return_value=SimpleNamespace(updated=1, encoded=2, reused=0)
        ) as call:
            mg.build(self.root, "cuda")
            call.assert_called_once_with(device="cuda")

    def test_resources_fallback(self):
        with patch.object(ws, "gpu", side_effect=subprocess.TimeoutExpired("nvidia-smi", 3)):
            self.assertIn("GPU  —", ws.resources())

    def test_gpu_sample(self):
        with (
            patch.object(ws.shutil, "which", return_value="/usr/bin/nvidia-smi"),
            patch.object(Path, "is_file", return_value=True),
            patch.object(
                ws.subprocess, "run", return_value=SimpleNamespace(stdout="30, 1024, 4096\n")
            ),
        ):
            self.assertEqual(ws.gpu(), "GPU  30%     VRAM  1.0/4.0 GiB")
