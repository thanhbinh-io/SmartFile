"""Hồi quy sau QA vòng 2. Dữ liệu tạm, không cần tải mô hình."""
from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace as Obj
from unittest import TestCase
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from smartfile import service, tags, watcher, repository
from smartfile.gui import structure, library, workspace
from smartfile.rag import answer


class SyncTests(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(base / "state")))
        self.a, self.b = base / "A", base / "B"
        self.a.mkdir()
        self.b.mkdir()
        (self.b / "b.txt").write_bytes(b"only-b")

    def test_initial_failure_then_switch(self):
        def switch(message):
            if "Tạm dừng" in message:
                service.index(self.b)
            else:
                stop.set()
        stop = Event()
        with patch.object(watcher, "Observer") as factory:
            factory.return_value.start.side_effect = [OSError("offline"), None]
            with self.assertRaises(RuntimeError):
                watcher.watch_folder(self.a, notify=switch, stop=stop, reconnect=0)
        self.assertEqual(library.active(), self.b)
        self.assertTrue(service.find("only-b"))

    def test_retry_without_switch(self):
        stop = Event()
        with patch.object(watcher, "Observer") as factory:
            factory.return_value.start.side_effect = [OSError("offline"), None]
            watcher.watch_folder(self.a, stop=stop, reconnect=0,
                                 notify=lambda msg: stop.set() if "Đang theo dõi" in msg else None)
        self.assertEqual(library.active(), self.a)

    def test_epoch_and_rollback(self):
        service.index(self.b)
        version = repository.selection_version()
        service.index(self.b)
        with self.assertRaises(RuntimeError):
            service.index(self.a, expected_version=version)
        self.assertEqual(library.active(), self.b)
        self.assertEqual(repository.selection_version(), version+1)

    def conflict(self, partial):
        dst, src = self.a / "AbC.txt", self.a / "abc.txt"
        dst.write_bytes(b"old")
        service.index(self.a)
        tags.assign(service.find("abc")[0].id, ["Cũ"])
        dst.unlink()
        service.index(self.a)
        src.write_bytes(b"new")
        service.index(self.a)
        hit = service.find("abc")[0]
        tags.assign(hit.id, ["Mới"])
        workspace.mark(self.a, hit)
        src.rename(dst)
        (self.a / "added.md").write_bytes(b"added")
        report = (watcher.sync(self.a, {src.name, dst.name, "added.md"})
                  if partial else service.index(self.a))
        self.assertIn("tag missing", report.notices[dst.name])
        self.assertEqual(tags.show(hit.id)[1], ["Mới"])
        self.assertIn(hit.id, workspace.lists(self.a)[0])
        self.assertEqual(service.find("abc")[0].path.name, dst.name)
        other = service.find("added")[0]
        service.index(self.a)
        self.assertEqual(len(tags.missing()), 1)
        key, name = tags.missing()[0]
        self.assertEqual(name, "Cũ")
        self.assertEqual(tags.rebind(key, other.id)[1], ["Cũ"])
        self.assertFalse(tags.missing())
        self.assertEqual(dst.read_bytes(), b"new")

    def test_conflict_scan(self):
        self.conflict(False)

    def test_conflict_watch(self):
        self.conflict(True)

    def test_folder_note(self):
        child = self.a / "Học tập"
        child.mkdir()
        editor = Obj(win=None, root=self.a, items={"học tập": "Mô tả"}, fill=Mock(), error=Mock())
        with patch.object(structure.filedialog, "askdirectory", return_value=str(child)):
            structure.Editor.pick(editor)
        editor.fill.assert_called_once_with("học tập", "Mô tả")


class AnswerTests(TestCase):
    def select(self, question, *texts, draft="?"):
        return answer._select(question, [Obj(excerpt=t) for t in texts], Obj(text=draft, capped=False))

    def test_where_is_not_when(self):
        q = "Nhóm gửi báo cáo khi nào?"
        t = "Nhóm gửi báo cáo vào thư mục lưu trữ."
        for draft in ("?", t + " [S1]", t):
            self.assertFalse(self.select(q, t, draft=draft)[-1])

    def test_time_reference(self):
        self.assertEqual(self.select("Nhóm gửi báo cáo khi nào?", "Tệp khác.",
                                    "Nhóm gửi báo cáo vào ngày 12.")[2], (2,))

    def test_count_with_classifier(self):
        q = "Nhóm có bao nhiêu tài liệu?"
        for t in ("Nhóm có 5 bản tài liệu.", "Nhóm có 5 tài liệu."):
            self.assertTrue(self.select(q, t)[-1])
        self.assertFalse(self.select(q, "Nhóm có 5 tài khoản.")[-1])

    def test_compound_numbers(self):
        q = "Trong tuần 3 nhóm có bao nhiêu buổi họp?"
        for n in ("3", "mười lăm", "hai mươi mốt", "hai mươi tư"):
            t = f"Trong tuần 3 nhóm có {n} buổi họp."
            self.assertEqual(self.select(q, "Khác.", t, draft="[S1] " + q)[1], t + " [S2]")

    def test_ambiguous_or_missing(self):
        q = "Nhóm có bao nhiêu buổi họp?"
        self.assertFalse(self.select(q, "Nhóm có 3 buổi họp.", "Nhóm có 4 buổi họp.")[-1])
        self.assertFalse(self.select(q, "Nhóm có 3 buổi họp.", "Nhóm có 4 buổi họp.",
                                     draft="Nhóm có 3 buổi họp. [S1]")[-1])
        for text in ("Nhóm có buổi họp lúc 9 giờ.", "Nhóm có 4 buổi học.", "Nhóm có 4 buổi họp?"):
            self.assertFalse(self.select(q, text)[-1])
