import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from smartfile import folders, moves, service, tags


class MoveTests(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(base / "state")))
        self.root = base / "Demo"
        self.directory = "Thực tập/Báo cáo"
        (self.root / self.directory).mkdir(parents=True)
        self.src = self.root / "old.txt"
        self.src.write_bytes(b"uniquecontent")
        service.index(self.root)
        self.hit = service.find("old.txt")[0]
        tags.assign(self.hit.id, ["FPT"])
        folders.save(self.root, folders.add({}, self.directory), {})
        self.plan = moves.prepare(self.root, self.hit, self.directory, "new.txt")
        self.dst = self.root / self.plan.new

    def undo(self):
        return moves.reverse(self.root, moves.history(self.root))

    def test_roundtrip(self):
        self.assertEqual(moves.apply(self.plan), self.dst)
        self.assertFalse(self.src.exists())
        self.assertEqual(tags.show(self.hit.id), (self.dst, ["FPT"]))
        self.assertEqual(service.find("new.txt")[0].id, self.hit.id)
        self.assertEqual(service.find("uniquecontent")[0].path, self.dst)
        service.index(self.root)
        moves.apply(self.undo())
        self.assertEqual(tags.show(self.hit.id), (self.src, ["FPT"]))
        self.assertIsNone(self.undo())
        self.assertEqual(self.src.read_bytes(), b"uniquecontent")

    def test_existing(self):
        self.dst.write_bytes(b"keep")
        with self.assertRaises(ValueError):
            moves.apply(self.plan)
        self.assertEqual(self.dst.read_bytes(), b"keep")
        self.assertTrue(self.src.exists())

    def test_race(self):
        real = moves._rename
        def race(a, b):
            b.write_bytes(b"keep")
            real(a, b)
        with patch.object(moves, "_rename", race), self.assertRaises(OSError):
            moves.apply(self.plan)
        self.assertEqual(self.dst.read_bytes(), b"keep")
        self.assertEqual(tags.show(self.hit.id), (self.src, ["FPT"]))
        self.assertEqual(moves.history(self.root), [])

    def test_bad_input(self):
        for name in ["../evil.txt", "CON.txt", "x.exe", "a:b.txt", "a/b.txt", "x.txt."]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                moves.prepare(self.root, self.hit, self.directory, name)

    def test_changed(self):
        self.src.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            moves.apply(self.plan)

    def test_undo_changed(self):
        moves.apply(self.plan)
        self.dst.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            moves.apply(self.undo())
        self.assertTrue(self.dst.exists())

    def test_undo_conflict(self):
        moves.apply(self.plan)
        self.src.write_bytes(b"other")
        with self.assertRaises(ValueError):
            moves.apply(self.undo())
        self.assertEqual(self.src.read_bytes(), b"other")
        self.assertTrue(self.dst.exists())

    def test_other_root(self):
        service.index(self.dst.parent)
        with self.assertRaises(ValueError):
            moves.apply(self.plan)

    def test_failed_verification(self):
        with patch.object(moves, "fingerprint", side_effect=[self.plan.stamp, "bad"]), self.assertRaises(ValueError):
            moves.apply(self.plan)
        self.assertTrue(self.src.exists())
        self.assertFalse(self.dst.exists())
        self.assertEqual(tags.show(self.hit.id), (self.src, ["FPT"]))

    def test_undo_twice(self):
        moves.apply(self.plan)
        undo = self.undo()
        moves.apply(undo)
        with self.assertRaises(ValueError):
            moves.apply(undo)

    def test_missing_folder(self):
        self.dst.parent.rmdir()
        with self.assertRaises(ValueError):
            moves.apply(self.plan)

    def test_old_tags(self):
        self.dst.write_bytes(b"old")
        service.index(self.root)
        tags.assign(service.find("new.txt")[0].id, ["old"])
        self.dst.unlink()
        service.index(self.root)
        with self.assertRaises(ValueError):
            moves.apply(self.plan)
