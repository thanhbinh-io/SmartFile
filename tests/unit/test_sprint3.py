"""Sprint 3: chỉ thao tác trong thư mục thử nghiệm tạm."""
import os
from pathlib import Path
from queue import Queue
import sys
from tempfile import TemporaryDirectory
from threading import Thread, Event
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from watchdog.events import (
    DirCreatedEvent, FileDeletedEvent, FileModifiedEvent, FileMovedEvent,
    FileOpenedEvent, EventsLostEvent
)
from smartfile import service
from smartfile.watcher import Changes, sync, watch_folder


class WatchTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "TaiLieu"
        self.root.mkdir()
        self.app = self.base / "Local"
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.app)}))
        self.a = self.root / "note.md"
        self.a.write_text("Dữ liệu mẫu", encoding="utf-8")
        self.b = self.root / "other.txt"
        self.b.write_text("Giữ nguyên", encoding="utf-8")
        service.index(self.root)
        self.events = Changes(self.root)

    def test_batch_deduplication(self):
        for _ in range(20):
            self.events.dispatch(FileModifiedEvent(str(self.a)))
        self.assertEqual(self.events.take(), {"note.md"})
        self.assertFalse(self.events.ready.is_set())

    def test_excluded_and_outside(self):
        for path in [self.base / "outside.txt", self.root / ".." / "x.md"]:
            self.events.dispatch(FileModifiedEvent(str(path)))
        self.events.dispatch(FileOpenedEvent(str(self.a)))
        events = Changes(self.base)
        events.dispatch(FileModifiedEvent(str(self.app / "SmartFile" / "index.sqlite3")))
        self.assertEqual(events.take(), set())
        self.assertEqual(self.events.take(), set())

    def test_move_across_boundary(self):
        out = self.base / "away.md"
        self.a.rename(out)
        self.events.dispatch(FileMovedEvent(str(self.a), str(out)))
        batch = self.events.take()
        self.assertEqual(batch, {"note.md"})
        sync(self.root, batch)
        self.assertEqual(service.find("dữ liệu"), [])
        out.rename(self.a)
        self.events.dispatch(FileMovedEvent(str(out), str(self.a)))
        sync(self.root, self.events.take())
        self.assertEqual(len(service.find("dữ liệu")), 1)

    def test_only_changed_file_is_read(self):
        self.a.write_text("Thay đổi", encoding="utf-8")
        with patch.object(service, "read_content", wraps=service.read_content) as read:
            sync(self.root, {"note.md"})
            self.assertEqual(read.call_count, 1)
        self.assertEqual(len(service.find("thay đổi")), 1)
        self.assertEqual(len(service.find("Giữ nguyên")), 1)
        self.assertEqual(service.find("Dữ liệu"), [])

    def test_stale_event_after_recreate(self):
        self.a.unlink()
        self.a.write_text("Phiên bản mới", encoding="utf-8")
        self.events.dispatch(FileDeletedEvent(str(self.a)))
        sync(self.root, self.events.take())
        self.assertEqual(len(service.find("phiên bản mới")), 1)

    def test_directory_move_and_overflow(self):
        sub = self.root / "Sub"
        sub.mkdir()
        self.a.rename(sub / self.a.name)
        self.events.dispatch(DirCreatedEvent(str(sub)))
        self.assertIsNone(self.events.take())
        self.events.dispatch(EventsLostEvent(str(self.root), is_directory=True))
        sync(self.root, self.events.take())
        self.assertEqual(service.find("note.md")[0].path, sub / "note.md")

    def test_windows_directory_removed_as_file(self):
        sub = self.root / "Sub"
        sub.mkdir()
        self.a.rename(sub / self.a.name)
        sync(self.root, None)
        sub.rename(self.base / "gone")
        self.events.dispatch(FileDeletedEvent(str(sub)))
        sync(self.root, self.events.take())
        self.assertEqual(service.find("note.md"), [])
        self.assertEqual(len(service.find("other.txt")), 1)

    def test_missing_root_preserves_index(self):
        offline = self.base / "offline"
        self.root.rename(offline)
        with self.assertRaises(OSError):
            sync(self.root, {"note.md", "other.txt"})
        self.assertEqual(len(service.find("dữ liệu")), 1)
        (offline / self.a.name).write_text("Khôi phục", encoding="utf-8")
        offline.rename(self.root)
        sync(self.root, None)
        self.assertEqual(len(service.find("Khôi phục")), 1)
        self.assertEqual(service.find("dữ liệu"), [])

    def test_error_and_recovery(self):
        self.a.write_bytes(b"\xff")
        self.assertIn("note.md", sync(self.root, {"note.md"}).errors)
        self.assertFalse(service.find("dữ liệu"))
        self.a.write_text("Đã sửa", encoding="utf-8")
        sync(self.root, {"note.md"})
        self.assertEqual(len(service.find("Đã sửa")), 1)

    def test_real_observer(self):
        stop = Event()
        messages = Queue()
        thread = Thread(target=watch_folder, args=(self.root,), daemon=True,
                        kwargs=dict(stop=stop, notify=messages.put, delay=.05, reconnect=.2))
        thread.start()
        def wait_for(check):
            end = time.monotonic() + 8
            while time.monotonic() < end:
                if check():
                    return
                time.sleep(.05)
            self.fail(f"Quá thời gian chờ. {list(messages.queue)}")
        try:
            self.assertIn("Đang theo dõi", messages.get(timeout=8))
            doc = self.root / "Bài tập.txt"
            doc.write_text("Học lập trình", encoding="utf-8-sig")
            wait_for(lambda: len(service.find("lập trình")) == 1)
            doc.write_text("Họp cuối tuần", encoding="utf-8")
            wait_for(lambda: len(service.find("cuối tuần")) == 1)
            self.assertFalse(service.find("lập trình"))
            renamed = doc.rename(self.root / "Họp.txt")
            wait_for(lambda: len(service.find("Họp.txt")) == 1)
            self.assertFalse(service.find("Bài tập.txt"))
            folder = self.root / "Tuan3"
            folder.mkdir()
            dest = renamed.rename(folder / renamed.name)
            wait_for(lambda: any(hit.path == dest for hit in service.find("cuối tuần")))
            dest.unlink()
            wait_for(lambda: not service.find("cuối tuần"))
            self.assertTrue(thread.is_alive())
        finally:
            stop.set()
            thread.join(5)
            self.assertFalse(thread.is_alive())
