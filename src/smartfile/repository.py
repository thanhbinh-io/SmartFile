"""Chỉ mục metadata SQLite cho Sprint 1."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import sqlite3

from .paths import checked_root, search_key, state_dir
from .scanner import ScanReport

SCHEMA = """
CREATE TABLE IF NOT EXISTS roots (
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL UNIQUE,
    active INTEGER NOT NULL DEFAULT 0 CHECK(active IN (0,1)),
    last_complete_scan TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_root ON roots(active) WHERE active=1;
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    root_id INTEGER NOT NULL REFERENCES roots(id) ON DELETE CASCADE,
    relative_path TEXT NOT NULL,
    name_key TEXT NOT NULL,
    path_key TEXT NOT NULL,
    size_bytes INTEGER NOT NULL CHECK(size_bytes >= 0),
    modified_ns INTEGER NOT NULL,
    read_state TEXT NOT NULL DEFAULT 'metadata'
        CHECK(read_state IN ('metadata','ready','error')),
    body TEXT,
    body_key TEXT,
    UNIQUE(root_id, relative_path),
    CHECK ((read_state='ready' AND body IS NOT NULL AND body_key IS NOT NULL)
        OR (read_state<>'ready' AND body IS NULL AND body_key IS NULL))
);
"""


@contextmanager
def connect(*, create=False):
    path = state_dir() / "index.sqlite3"
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
    elif not path.exists():
        raise ValueError("Chưa có chỉ mục. Hãy chạy lệnh scan trước.")
    db = sqlite3.connect(path)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        if create:
            db.executescript(SCHEMA)
        with db:
            yield db
    finally:
        db.close()


def save(report: ScanReport) -> None:
    root = str(report.root)
    with connect(create=True) as db:
        db.execute("UPDATE roots SET active=0 WHERE active=1")
        db.execute("""INSERT INTO roots(path,active) VALUES(?,1)
                      ON CONFLICT(path) DO UPDATE SET active=1""", (root,))
        rid = db.execute("SELECT id FROM roots WHERE active=1").fetchone()[0]
        previous = {row[0] for row in db.execute(
            "SELECT relative_path FROM files WHERE root_id=?", (rid,)
        )}
        for item in report.files:
            previous.discard(item.relative)
            db.execute("""
                INSERT INTO files(root_id,relative_path,name_key,path_key,size_bytes,modified_ns)
                VALUES (?,?,?,?,?,?)
                ON CONFLICT(root_id,relative_path) DO UPDATE SET
                size_bytes=excluded.size_bytes, modified_ns=excluded.modified_ns
            """, (rid, item.relative, search_key(PurePosixPath(item.relative).name),
                  search_key(item.relative), item.size, item.modified_ns))

        # Giữ đường dẫn cũ nếu lần quét này không kiểm tra được nhánh đó.
        for rel in previous:
            if any(rel == p or rel.startswith(p + "/") for p in report.errors):
                continue
            db.execute("DELETE FROM files WHERE root_id=? AND relative_path=?", (rid, rel))
        if not report.errors:
            db.execute("UPDATE roots SET last_complete_scan=? WHERE id=?",
                       (datetime.now(timezone.utc).isoformat(), rid))
        if checked_root(report.root) != report.root:
            raise OSError("Thư mục gốc đã thay đổi. Hủy cập nhật.")


def matches(key: str):
    with connect() as db:
        return db.execute("""
            SELECT f.id, r.path, f.relative_path, instr(f.name_key,:q)>0 AS by_name
            FROM files f JOIN roots r ON f.root_id=r.id
            WHERE r.active=1 AND instr(f.path_key,:q)>0
            ORDER BY by_name DESC, f.path_key, f.relative_path
        """, {"q": key}).fetchall()


def lookup(file_id: int) -> tuple[Path, str]:
    with connect() as db:
        row = db.execute("""
            SELECT r.path, f.relative_path FROM files f JOIN roots r ON f.root_id=r.id
            WHERE r.active=1 AND f.id=?
        """, (file_id,)).fetchone()
        if row is None:
            raise ValueError("Mã tệp không còn hợp lệ. Hãy tìm lại.")
        return Path(row["path"]), row["relative_path"]
