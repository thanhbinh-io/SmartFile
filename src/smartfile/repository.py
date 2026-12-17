"""Chỉ mục SQLite cục bộ cho tên, đường dẫn và văn bản UTF-8."""
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import sqlite3

from .paths import checked_root, search_key, state_dir
from .reader import Content
from .scanner import FileInfo, ScanReport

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


def save(report: ScanReport, records: Iterable[tuple[FileInfo, Content]],
         *, touched: set[str] | None = None) -> None:
    """Quét toàn bộ nếu touched là None, ngược lại chỉ đối chiếu các đường dẫn đã nhận."""
    root = str(report.root)
    with connect(create=touched is None) as db:
        db.execute("BEGIN IMMEDIATE")
        if touched is None:
            db.execute("UPDATE roots SET active=0 WHERE active=1")
            db.execute("""INSERT INTO roots(path,active) VALUES(?,1)
                          ON CONFLICT(path) DO UPDATE SET active=1""", (root,))
        active = db.execute("SELECT id FROM roots WHERE active=1 AND path=?", (root,)).fetchone()
        if active is None:
            raise RuntimeError("Thư mục đang chọn đã đổi. Hãy khởi động lại watch.")
        rid = active[0]
        if touched is None:
            previous = {row[0] for row in db.execute(
                "SELECT relative_path FROM files WHERE root_id=?", (rid,)
            )}
        else:
            previous = touched.copy()
        for item, content in records:
            previous.discard(item.relative)
            db.execute("""
                INSERT INTO files(root_id,relative_path,name_key,path_key,size_bytes,modified_ns,
                                  read_state,body,body_key)
                VALUES (?,?,?,?,?,?,?,?,?)
                ON CONFLICT(root_id,relative_path) DO UPDATE SET
                size_bytes=excluded.size_bytes, modified_ns=excluded.modified_ns,
                read_state=excluded.read_state, body=excluded.body, body_key=excluded.body_key
            """, (rid, item.relative, search_key(PurePosixPath(item.relative).name),
                  search_key(item.relative), item.size, item.modified_ns,
                  content.state, content.body, content.key))

        # Giữ đường dẫn cũ nếu lần quét này không kiểm tra được nhánh đó.
        for rel in previous:
            if (rel in report.errors or
                    any(p.as_posix() in report.errors for p in PurePosixPath(rel).parents)):
                # Không trả về đoạn trích cũ nếu không thể kiểm tra lại tệp.
                db.execute("""UPDATE files SET read_state='error', body=NULL, body_key=NULL
                              WHERE root_id=? AND relative_path=?""", (rid, rel))
                continue
            db.execute("DELETE FROM files WHERE root_id=? AND relative_path=?", (rid, rel))
            if touched is not None:
                # Windows có thể báo thư mục đã xóa dưới dạng FileDeletedEvent.
                prefix = rel + "/"
                db.execute("""DELETE FROM files WHERE root_id=?
                              AND substr(relative_path,1,?)=?""", (rid, len(prefix), prefix))
        if touched is None and not report.errors:
            db.execute("UPDATE roots SET last_complete_scan=? WHERE id=?",
                       (datetime.now(timezone.utc).isoformat(), rid))
        if checked_root(report.root) != report.root:
            raise OSError("Thư mục gốc đã thay đổi. Hủy cập nhật.")


def matches(path_query: str, text_query: str) -> Iterator[tuple[sqlite3.Row, str | None]]:
    # Chỉ lấy thân bài cho kết quả khớp nội dung, từng dòng một.
    with connect() as db:
        db.execute("BEGIN")  # Giữ kết quả và đoạn trích trong cùng một ảnh chụp.
        rows = db.execute("""
            WITH hits AS (
                SELECT f.id, r.path, f.relative_path, f.path_key, f.read_state,
                       CASE WHEN instr(f.name_key,:path)>0 THEN 0
                            WHEN instr(f.path_key,:path)>0 THEN 1 ELSE 2 END AS priority,
                       instr(f.body_key,:text) AS position
                FROM files f JOIN roots r ON f.root_id=r.id
                WHERE r.active=1
            )
            SELECT * FROM hits WHERE priority<2 OR position>0
            ORDER BY priority, path_key, relative_path
        """, {"path": path_query, "text": text_query})
        for row in rows:
            body = None
            if row["position"]:
                body = db.execute("SELECT body FROM files WHERE id=?", (row["id"],)).fetchone()[0]
            yield row, body


def lookup(file_id: int) -> tuple[Path, str]:
    with connect() as db:
        row = db.execute("""
            SELECT r.path, f.relative_path FROM files f JOIN roots r ON f.root_id=r.id
            WHERE r.active=1 AND f.id=?
        """, (file_id,)).fetchone()
        if row is None:
            raise ValueError("Mã tệp không còn hợp lệ. Hãy tìm lại.")
        return Path(row["path"]), row["relative_path"]
