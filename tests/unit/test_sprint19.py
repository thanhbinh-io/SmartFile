import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from smartfile import folders as f, service


class FolderTests(TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(self.base / "state")))
        self.root = self.base / "Thư viện"
        self.root.mkdir()
        service.index(self.root)
        self.items = f.add({}, "Thực tập/Báo cáo tuần", "Tài liệu thực tập")

    def plan(self):
        f.save(self.root, self.items, {})
        return f.preview(self.root, self.items)

    def test_nested_and_case(self):
        items = f.add(self.items, "thực tập\\Họp")
        self.assertEqual(len(items), 3)
        self.assertIn("Thực tập/Họp", items)

    def test_save_without_creation(self):
        self.plan()
        self.assertEqual(f.load(self.root), self.items)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_create_and_repeat(self):
        plan = self.plan()
        self.assertEqual(f.apply(plan), 2)
        self.assertEqual(f.apply(f.preview(self.root, self.items)), 0)

    def test_preserve_originals(self):
        folder = self.root / "Thực tập"
        folder.mkdir()
        original = folder / "gốc.txt"
        original.write_bytes(b"saved")
        self.assertEqual(f.apply(self.plan()), 1)
        f.save(self.root, f.remove(self.items, "Thực tập"), self.items)
        self.assertTrue((folder / "Báo cáo tuần").is_dir())
        self.assertEqual(original.read_bytes(), b"saved")

    def test_prefix(self):
        more = f.add(self.items, "Thực tập 2")
        self.assertEqual(f.remove(more, "Thực tập"), {"Thực tập 2": ""})

    def test_reject_invalid_paths(self):
        for x in ("", ".", "a/../b", "/tmp", "D:\\abc", "D:abc", "a//b", "a/",
                  "CON.txt", "nul", "aux .md", "LPT1", "ab.", "a ", "a:b", "a*"):
            with self.subTest(x=x), self.assertRaises(ValueError):
                f.add({}, x)

    def test_preflight_collision(self):
        self.items = f.add(self.items, "A")
        (self.root / "Thực tập").write_bytes(b"data")
        with self.assertRaises(ValueError):
            f.apply(self.plan())
        self.assertFalse((self.root / "A").exists())

    def test_late_change(self):
        plan = self.plan()
        (self.root / "Thực tập").mkdir()
        with self.assertRaises(ValueError):
            f.apply(plan)

    def test_isolation(self):
        plan = self.plan()
        other = self.base / "Khác"
        other.mkdir()
        service.index(other)
        self.assertEqual(f.load(other), {})
        with self.assertRaises(ValueError):
            f.apply(plan)

    def test_stale_editor(self):
        self.plan()
        with self.assertRaises(ValueError):
            f.save(self.root, {}, {})

    def test_changed_plan(self):
        plan = self.plan()
        f.save(self.root, {}, self.items)
        with self.assertRaises(ValueError):
            f.apply(plan)

    def test_reparse(self):
        target = self.root / "Thực tập"
        target.mkdir()
        with patch.object(f, "is_link", return_value=True):
            with self.assertRaises(ValueError):
                f.apply(self.plan())
        self.assertEqual(list(target.iterdir()), [])

    def test_link(self):
        other = self.base / "Khác"
        other.mkdir()
        try:
            (self.root / "Thực tập").symlink_to(other, target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        with self.assertRaises(ValueError):
            f.apply(self.plan())
        self.assertEqual(list(other.iterdir()), [])

    def test_invalid_structure(self):
        with self.assertRaises(ValueError):
            f.save(self.root, {"A/B":""}, {})
        with self.assertRaises(ValueError):
            f.save(self.root, {"A":"", "a":""}, {})
