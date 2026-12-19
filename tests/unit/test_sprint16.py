import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from smartfile import service
from smartfile.gui import library


class DesktopTests(TestCase):
    def setUp(self):
        temp = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(temp / "state")))
        self.folder = temp / "docs"
        self.folder.mkdir()
        (self.folder / "A.txt").write_text("Tổng hợp phản hồi.", encoding="utf8")
        (self.folder / "B.md").write_text("", encoding="utf8")

    def test_missing_index(self):
        with self.assertRaises(ValueError):
            library.load()
        self.assertFalse(Path(os.environ["LOCALAPPDATA"]).exists())

    def test_all_including_empty(self):
        service.index(self.folder)
        self.assertEqual(len(library.load().hits), 2)

    def test_vietnamese(self):
        service.index(self.folder)
        self.assertIn("phản hồi", library.load("PHẢN HỒI").hits[0].snippet)

    def test_extension(self):
        service.index(self.folder)
        self.assertEqual(library.load(kind="Markdown").hits[0].path.name, "B.md")
        self.assertFalse(library.load("phản hồi", "Markdown").hits)

    def test_limit(self):
        service.index(self.folder)
        with patch.object(library, "LIMIT", 1):
            page = library.load(order="Lớn nhất")
            self.assertTrue(page.more)
            self.assertEqual([h.path.name for h in page.hits], ["A.txt"])

    def test_folder(self):
        service.index(self.folder)
        with patch.object(library.opener, "launch") as open_path:
            library.launch(library.load("A.txt").hits[0], folder=True)
            open_path.assert_called_once_with(self.folder)

    def test_removed_file(self):
        service.index(self.folder)
        h = library.load("A.txt").hits[0]
        h.path.unlink()
        with patch.object(library.opener, "launch") as call:
            with self.assertRaises((OSError, ValueError)):
                library.launch(h)
            call.assert_not_called()

    def test_changed_root(self):
        service.index(self.folder)
        h = library.load("A.txt").hits[0]
        with patch.object(library.repository, "lookup", return_value=(self.folder, "B.md")):
            with self.assertRaises(ValueError):
                library.launch(h)
