"""Nhãn thủ công của từng thư mục gốc, lưu ngoài chỉ mục có thể tái tạo."""
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
import unicodedata

from .paths import checked_file, state_dir
from .repository import connect


SCHEMA = """
CREATE TABLE IF NOT EXISTS labels.tags (
    id INTEGER PRIMARY KEY,
    root TEXT NOT NULL,
    name TEXT NOT NULL,
    name_key TEXT NOT NULL,
    UNIQUE(root, name_key)
);
CREATE TABLE IF NOT EXISTS labels.file_tags (
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    relative_path TEXT NOT NULL,
    PRIMARY KEY(tag_id, relative_path)
);
CREATE INDEX IF NOT EXISTS labels.by_path ON file_tags(relative_path, tag_id);
"""


def _label(value: str) -> tuple[str, str]:
    if not value.isprintable():
        raise ValueError("Tên nhãn chứa ký tự điều khiển.")
    name = unicodedata.normalize("NFC", " ".join(value.split()))
    if not name:
        raise ValueError("Tên nhãn không được để trống.")
    return name, name.casefold()


@contextmanager
def _session(*, write=False):
    # Cùng một giao dịch để ID luôn được giải theo đúng thư mục đang chọn.
    with connect() as db:
        db.execute("ATTACH DATABASE ? AS labels", (str(state_dir() / "tags.sqlite3"),))
        db.executescript(SCHEMA)
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        row = db.execute("SELECT id,path FROM roots WHERE active=1").fetchone()
        if row is None:
            raise ValueError("Hãy quét một thư mục bằng scan trước.")
        yield db, row["id"], row["path"]


def _relative(db, rid, file_id):
    if not 0 < file_id <= 2**63 - 1:
        raise ValueError("Mã tệp không hợp lệ.")
    row = db.execute("SELECT relative_path FROM files WHERE id=? AND root_id=?",
                     (file_id, rid)).fetchone()
    if row is None:
        raise ValueError("Không có mã tệp này trong thư mục đang chọn. Hãy tìm lại.")
    return row[0]


def _tag(db, root, value, *, create=False):
    name, key = _label(value)
    if create:
        db.execute("""INSERT INTO labels.tags(root,name,name_key) VALUES(?,?,?)
                      ON CONFLICT(root,name_key) DO NOTHING""", (root, name, key))
    row = db.execute("SELECT id,name FROM labels.tags WHERE root=? AND name_key=?",
                     (root, key)).fetchone()
    if row is None:
        raise ValueError(f"Không có nhãn “{name}” trong thư mục đang chọn.")
    return row


def create(name):
    with _session(write=True) as (db, _, root):
        return _tag(db, root, name, create=True)["name"]


def _names(db, root, rel):
    return [r[0] for r in db.execute("""
        SELECT t.name FROM labels.tags t JOIN labels.file_tags ft ON ft.tag_id=t.id
        WHERE t.root=? AND ft.relative_path=? ORDER BY t.name_key
    """, (root, rel))]


def show(file_id):
    with _session() as (db, rid, root):
        rel = _relative(db, rid, file_id)
        return Path(root) / rel, _names(db, root, rel)


def inventory(file_id):
    """Đọc danh mục và nhãn đã gắn trong cùng phạm vi, không tạo DB khi xem trước."""
    with connect() as db:
        path = state_dir() / "tags.sqlite3"
        attached = path.is_file()
        if attached:
            db.execute("ATTACH DATABASE ? AS labels", (str(path),))
        db.execute("BEGIN")
        row = db.execute("SELECT id,path FROM roots WHERE active=1").fetchone()
        if row is None:
            raise ValueError("Chưa chọn thư mục. Hãy chạy scan.")
        rel = _relative(db, row["id"], file_id)
        target = Path(row["path"]) / rel
        if not attached:
            return target, (), ()
        catalog = tuple(r[0] for r in db.execute(
            "SELECT name FROM labels.tags WHERE root=? ORDER BY name_key", (row["path"],)))
        return target, tuple(_names(db, row["path"], rel)), catalog


def assign(file_id, names, *, remove=False, before_write=None):
    """Gắn hoặc gỡ cả nhóm trong một giao dịch. Gắn lặp không sinh bản sao."""
    if not names:
        raise ValueError("Cần ít nhất một nhãn.")
    with _session(write=True) as (db, rid, root):
        rel = _relative(db, rid, file_id)
        if not remove:
            checked_file(Path(root), rel)
        if before_write is not None:
            before_write()
        for name in names:
            row = _tag(db, root, name, create=not remove)
            if remove:
                db.execute("DELETE FROM labels.file_tags WHERE tag_id=? AND relative_path=?",
                           (row["id"], rel))
            else:
                db.execute("""INSERT INTO labels.file_tags(tag_id,relative_path) VALUES(?,?)
                              ON CONFLICT(tag_id,relative_path) DO NOTHING""", (row["id"], rel))
        return Path(root) / rel, _names(db, root, rel)


def list_tags():
    """Đếm riêng tệp đang được lập chỉ mục và liên kết không còn khớp."""
    with _session() as (db, rid, root):
        rows = db.execute("""
            SELECT t.name, COUNT(f.id), COUNT(ft.tag_id)-COUNT(f.id)
            FROM labels.tags t
            LEFT JOIN labels.file_tags ft ON ft.tag_id=t.id
            LEFT JOIN files f ON f.root_id=? AND f.relative_path=ft.relative_path
            WHERE t.root=? GROUP BY t.id ORDER BY t.name_key
        """, (rid, root))
        return [tuple(r) for r in rows]


def label_keys(names):
    return sorted({_label(name)[1] for name in names})


def find(names):
    """Tìm các tệp mang đủ mọi nhãn đã chọn trong gốc hiện tại."""
    keys = label_keys(names)
    if not keys:
        raise ValueError("Cần ít nhất một nhãn.")
    marks = ",".join("?" for _ in keys)
    with _session() as (db, rid, root):
        rows = db.execute(f"""
            SELECT f.id,f.relative_path FROM labels.tags t
            JOIN labels.file_tags ft ON ft.tag_id=t.id
            JOIN files f ON f.relative_path=ft.relative_path AND f.root_id=?
            WHERE t.root=? AND t.name_key IN ({marks})
            GROUP BY f.id HAVING COUNT(*)=?
            ORDER BY f.path_key,f.relative_path
        """, (rid, root, *keys, len(keys)))
        return [(row[0], Path(root) / row[1]) for row in rows]


def rename(old, new):
    name, key = _label(new)
    with _session(write=True) as (db, _, root):
        row = _tag(db, root, old)
        if db.execute("SELECT 1 FROM labels.tags WHERE root=? AND name_key=? AND id<>?",
                      (root, key, row["id"])).fetchone():
            raise ValueError("Tên nhãn mới đã tồn tại.")
        db.execute("UPDATE labels.tags SET name=?,name_key=? WHERE id=?",
                   (name, key, row["id"]))
        return name


def delete(name, *, confirm=False):
    with _session(write=True) as (db, _, root):
        row = _tag(db, root, name)
        count = db.execute("SELECT COUNT(*) FROM labels.file_tags WHERE tag_id=?",
                           (row["id"],)).fetchone()[0]
        if not confirm:
            raise ValueError(f"Nhãn “{row['name']}” tại {root} có {count} liên kết. "
                             "Thêm --yes để xóa nhãn và các liên kết, giữ nguyên tệp.")
        db.execute("DELETE FROM labels.tags WHERE id=?", (row["id"],))
        return count


def missing():
    with _session() as (db, rid, root):
        return [tuple(r) for r in db.execute("""
            SELECT ft.relative_path,t.name FROM labels.file_tags ft
            JOIN labels.tags t ON t.id=ft.tag_id
            LEFT JOIN files f ON f.root_id=? AND f.relative_path=ft.relative_path
            WHERE t.root=? AND f.id IS NULL ORDER BY ft.relative_path,t.name_key
        """, (rid, root))]


def rebind(old_path, file_id):
    """Chuyển liên kết từ đường dẫn cũ vắng mặt đến tệp người dùng chọn."""
    old = PurePosixPath(old_path.replace("\\", "/")).as_posix()
    with _session(write=True) as (db, rid, root):
        rel = _relative(db, rid, file_id)
        target = checked_file(Path(root), rel)
        if db.execute("SELECT 1 FROM files WHERE root_id=? AND relative_path=?",
                      (rid, old)).fetchone():
            raise ValueError("Đường dẫn cũ vẫn có tệp trong chỉ mục. Hãy kiểm tra lại.")
        ids = [r[0] for r in db.execute("""
            SELECT t.id FROM labels.tags t JOIN labels.file_tags ft ON ft.tag_id=t.id
            WHERE t.root=? AND ft.relative_path=?
        """, (root, old))]
        if not ids:
            raise ValueError("Không có liên kết cần chuyển. Kiểm tra bằng tag missing.")
        for tag_id in ids:
            db.execute("INSERT OR IGNORE INTO labels.file_tags(tag_id,relative_path) VALUES(?,?)",
                       (tag_id, rel))
            db.execute("DELETE FROM labels.file_tags WHERE tag_id=? AND relative_path=?",
                       (tag_id, old))
        return target, _names(db, root, rel)
