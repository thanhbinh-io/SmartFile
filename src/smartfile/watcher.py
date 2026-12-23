"""Một Observer nhận sự kiện. Chỉ luồng điều phối cập nhật chỉ mục."""
import os
from pathlib import Path
import sqlite3
from threading import Event, Lock
from time import monotonic

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from . import repository, service
from .paths import checked_file, checked_root, state_dir
from .scanner import FileInfo, ScanReport


class Changes(FileSystemEventHandler):
    """Gom tên tệp vào hàng đợi hữu hạn. None yêu cầu quét toàn bộ."""
    def __init__(self, root: Path):
        self.root = root
        self.excluded = state_dir()
        self.ready = Event()
        self.lock = Lock()
        self.pending: set[str] | None = set()

    def on_any_event(self, event):
        kind = event.event_type
        if kind not in {"created", "modified", "moved", "deleted", "closed",
                        "attrib", "events_lost"}:
            return
        if event.is_directory and kind in {"modified", "attrib"}:
            return
        paths = set()
        for raw in (event.src_path, getattr(event, "dest_path", "")):
            if not raw:
                continue
            path = Path(os.fsdecode(raw))
            if not path.is_relative_to(self.root) or path.is_relative_to(self.excluded):
                continue
            rel = path.relative_to(self.root)
            if ".." not in rel.parts:
                paths.add(rel.as_posix())
        if not paths and kind != "events_lost":
            return
        with self.lock:
            if self.pending is not None:
                self.pending.update(paths)
                if (event.is_directory or kind == "events_lost" or "." in paths
                        or len(self.pending) > 512):
                    self.pending = None
            self.ready.set()

    def take(self) -> set[str] | None:
        with self.lock:
            result = self.pending
            self.pending = set()
            self.ready.clear()
            return result


def _check_root(root: Path, identity: os.stat_result) -> None:
    if checked_root(root) != root or not os.path.samestat(identity, root.stat()):
        raise OSError("Thư mục gốc đã thay đổi.")
    # Thư mục truy cập được nhưng rỗng khác với thư mục mất kết nối.
    with os.scandir(root) as entries:
        next(entries, None)


def sync(root: Path, names: set[str] | None) -> ScanReport:
    """Đối chiếu trạng thái cuối. Một lần đổi tên dùng cùng một giao dịch."""
    if names is None:
        return service.index(root, activate=False)
    report = ScanReport(root)
    seen = set()
    for rel in sorted(names):
        try:
            target = checked_file(root, rel)
            actual = target.relative_to(root).as_posix()
            info = target.stat()
        except FileNotFoundError:
            continue
        except (ValueError, NotADirectoryError):
            # Đổi loại tệp, liên kết hoặc sự kiện thư mục không rõ loại.
            return service.index(root, activate=False)
        except OSError as exc:
            report.errors[rel] = str(exc)
            continue
        if actual not in seen:
            report.files.append(FileInfo(actual, info.st_size, info.st_mtime_ns))
            seen.add(actual)
    repository.save(report, service._records(report), touched=names | seen)
    return report


def _warnings(report, notify):
    for path, message in report.notices.items():
        if "tag missing" in message:
            notify(f"{path!r} · {message}")


def _monitor(root, stop, notify, delay, retry, version):
    identity = root.stat()
    changes = Changes(root)
    if os.name == "nt":
        # Không tạo vòng lặp đọc → cập nhật giờ truy cập → đọc lại.
        from watchdog.observers.winapi import (
            FILE_NOTIFY_CHANGE_LAST_ACCESS, WATCHDOG_FILE_NOTIFY_FLAGS
        )
        observer = Observer(notify_filter=WATCHDOG_FILE_NOTIFY_FLAGS & ~FILE_NOTIFY_CHANGE_LAST_ACCESS)
    else:
        observer = Observer()
    observer.schedule(changes, str(root), recursive=True)
    observer.start()
    try:
        # Lắng nghe trước khi quét để không bỏ sót thay đổi lúc khởi động.
        report = service.index(root, activate=version is not None, expected_version=version)
        notify(f"Đang theo dõi {root} | Tệp: {len(report.files)} | Lỗi: {len(report.errors)} | Lưu ý: {len(report.notices)}")
        _warnings(report, notify)
        retry_at = monotonic() + retry if report.errors else None
        while not stop.is_set():
            pending = changes.ready.wait(0.5)
            if stop.is_set():
                break
            if not observer.is_alive() or not any(t.is_alive() for t in observer.emitters):
                raise OSError("Bộ theo dõi đã ngừng nhận sự kiện.")
            _check_root(root, identity)
            if not pending and (retry_at is None or monotonic() < retry_at):
                continue
            if pending and stop.wait(delay):
                break
            names = changes.take()
            if retry_at is not None and monotonic() >= retry_at:
                names = None
                retry_at = None
            _check_root(root, identity)
            report = sync(root, names)
            _warnings(report, notify)
            if report.errors and retry_at is None:
                retry_at = monotonic() + retry
            label = "Quét lại" if names is None else f"Đồng bộ {len(names)} đường dẫn"
            notify(f"{label} | Lỗi: {len(report.errors)} | Lưu ý: {len(report.notices)}")
    finally:
        observer.stop()
        observer.join()


def watch_folder(folder: Path, *, stop=None, notify=None, delay=0.35,
                 reconnect=2.0, retry=30.0):
    """Theo dõi đến khi nhận Ctrl+C hoặc stop. Yêu cầu gốc hợp lệ lúc bắt đầu."""
    root = checked_root(folder)
    if stop is None:
        stop = Event()
    if notify is None:
        notify = lambda message: print(message, flush=True)
    version = repository.selection_version()
    started = False

    def progress(message):
        nonlocal started
        started = True
        notify(message)

    while not stop.is_set():
        try:
            if checked_root(root) != root:
                raise OSError("Đường dẫn gốc đã đổi.")
            _monitor(root, stop, progress, delay, retry, None if started else version)
        except (OSError, ValueError, sqlite3.OperationalError) as exc:
            notify(f"Tạm dừng đồng bộ, sẽ thử lại sau {reconnect:g} giây. {exc}")
            stop.wait(reconnect)
