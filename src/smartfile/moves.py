"""Di chuyển nội bộ có kiểm tra, lưu lịch sử trong chỉ mục SQLite."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import os
import sys

from . import folders, repository, tags
from .paths import checked_file, search_key, state_dir


@dataclass(frozen=True)
class Move:
    root: Path
    file_id: int
    old: str
    new: str
    stamp: str
    undo_id: int = 0


def fingerprint(path):
    with path.open("rb") as stream:
        info = os.fstat(stream.fileno())
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return f"{info.st_dev}/{info.st_ino}/{info.st_size}/{info.st_mtime_ns}/{digest}"


def _validate(root, source, directory, name):
    if directory == ".":
        if source.parent != root:
            raise ValueError("Chỉ đổi tên tại gốc cho tệp đang ở gốc.")
    elif directory not in folders.load(root) or folders.inspect(root, directory) != "exists":
        raise ValueError("Hãy chọn một thư mục đã lưu và đã tạo.")
    if (folders.normalize(name) != name or "/" in name or
            Path(name).suffix.casefold() != source.suffix.casefold()):
        raise ValueError("Nhập tên tệp hợp lệ, giữ nguyên đuôi tệp.")


def prepare(root, hit, directory, name):
    _validate(root, hit.path, directory, name)
    active, old = repository.lookup(hit.id)
    if active != root or root / old != hit.path:
        raise ValueError("Tệp đã thay đổi. Hãy quét lại.")
    return Move(root, hit.id, old, name if directory == "." else directory + "/" + name, fingerprint(checked_file(root, old)))


def _rename(src, dst):
    # Không dùng replace hoặc rename POSIX thông thường vì có thể ghi đè.
    if sys.platform == "win32":
        os.rename(src, dst)
    elif sys.platform.startswith("linux"):
        import ctypes
        rename = ctypes.CDLL(None, use_errno=True).renameat2
        if rename(-100, os.fsencode(src), -100, os.fsencode(dst), 1):
            err = ctypes.get_errno()
            raise OSError(err, os.strerror(err), str(dst))
    else:
        raise OSError("Chỉ hỗ trợ Windows và Linux có renameat2.")


def _history(db, rid):
    db.execute("""CREATE TABLE IF NOT EXISTS move_log(
        id INTEGER PRIMARY KEY AUTOINCREMENT, root_id INTEGER, file_id INTEGER,
        old TEXT, new TEXT, stamp TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
        undone TEXT)""")
    return db.execute("""SELECT * FROM move_log WHERE root_id=?
                      ORDER BY id DESC""", (rid,)).fetchall()


def history(root):
    with tags._session() as (db, rid, active):
        if Path(active) != root:
            raise ValueError("Hãy tải lại thư viện.")
        return [dict(row) for row in _history(db, rid)]


def reversible(root, rows):
    """Lịch sử mới nhất trước. Bỏ qua mục còn phụ thuộc thao tác mới hơn."""
    used, paths = set(), set()
    for row in rows:
        if row["undone"]:
            continue
        pair = {search_key(row["new"]), search_key(row["old"])}
        if row["file_id"] not in used and paths.isdisjoint(pair):
            yield Move(root, row["file_id"], row["new"], row["old"], row["stamp"], row["id"])
        used.add(row["file_id"])
        paths.update(pair)


def reverse(root, rows, undo_id=None):
    return next((p for p in reversible(root, rows)
                 if undo_id is None or p.undo_id == undo_id), None)


def apply(plan):
    root, old, new = plan.root, plan.old, plan.new
    parent = Path(new).parent.as_posix()
    if not plan.undo_id:
        _validate(root, root / old, parent, Path(new).name)
        if new != (Path(new).name if parent == "." else parent + "/" + Path(new).name):
            raise ValueError("Đường dẫn đích không hợp lệ.")
    moved = False
    try:
        with tags._session(write=True) as (db, rid, active):
            if Path(active) != root:
                raise ValueError("Thư viện đã thay đổi.")
            rows = _history(db, rid)
            if plan.undo_id and reverse(root, rows, plan.undo_id) != plan:
                raise ValueError("Lịch sử đã thay đổi. Hãy mở lại.")
            row = db.execute("SELECT * FROM files WHERE id=? AND root_id=?",
                             (plan.file_id, rid)).fetchone()
            if not row or row["relative_path"] != old:
                raise ValueError("Tệp đã đổi vị trí. Hãy quét lại.")
            src = checked_file(root, old)
            dst = root / new
            if (not dst.is_relative_to(root) or ".." in Path(new).parts or
                    (parent != "." and folders.inspect(root, parent) != "exists") or
                    dst.resolve().is_relative_to(state_dir())):
                raise ValueError("Thư mục đích không còn hợp lệ.")
            case_only = (old != new and old.lower() == new.lower()
                         and src.parent == dst.parent and dst.name not in os.listdir(src.parent))
            if ((os.path.lexists(dst) and not (case_only and src.samefile(dst))) or db.execute(
                    "SELECT 1 FROM files WHERE root_id=? AND path_key=? AND id<>?",
                    (rid, search_key(new), plan.file_id)).fetchone()):
                raise ValueError("Tên đã tồn tại. Hãy chọn tên khác hoặc quét lại.")
            paths = db.execute("""SELECT DISTINCT relative_path FROM labels.file_tags
                JOIN labels.tags ON tag_id=tags.id WHERE root=?""", (active,))
            if any(p[0] != old and search_key(p[0]) == search_key(new) for p in paths):
                raise ValueError("Đích còn nhãn cũ. Hãy chọn tên khác.")
            st = src.stat()
            if ((st.st_size, st.st_mtime_ns) != (row["size_bytes"], row["modified_ns"])
                    or fingerprint(src) != plan.stamp):
                if plan.undo_id:
                    raise ValueError("Tệp đã sửa sau khi chuyển. Giữ nguyên tệp và chọn mục độc lập khác.")
                raise ValueError("Tệp đã thay đổi. Hãy quét lại.")
            db.execute("UPDATE files SET relative_path=?, name_key=?, path_key=? WHERE id=?",
                       (new, search_key(dst.name), search_key(new), plan.file_id))
            db.execute("""UPDATE labels.file_tags SET relative_path=? WHERE relative_path=?
                AND tag_id IN (SELECT id FROM labels.tags WHERE root=?)""", (new, old, active))
            if plan.undo_id:
                db.execute("UPDATE move_log SET undone=CURRENT_TIMESTAMP WHERE id=?", (plan.undo_id,))
            else:
                db.execute("INSERT INTO move_log(root_id,file_id,old,new,stamp) VALUES(?,?,?,?,?)",
                           (rid, plan.file_id, old, new, plan.stamp))
            if (checked_file(root, old) != src or not os.path.samestat(st, src.lstat())
                    or (parent != "." and folders.inspect(root, parent) != "exists")):
                raise ValueError("Nguồn hoặc thư mục đích vừa thay đổi.")
            _rename(src, dst)
            moved = True
            if fingerprint(checked_file(root, new)) != plan.stamp:
                raise ValueError("Tệp thay đổi khi di chuyển.")
    except BaseException:
        if moved:
            try:
                if not os.path.samestat(st, dst.lstat()):
                    raise ValueError("Đích đã đổi.")
                _rename(dst, src)
            except Exception as exc:
                raise RuntimeError(f"Cần kiểm tra {src} và {dst} rồi quét lại.") from exc
        raise
    return dst
