"""Cấu trúc lưu trữ theo thư viện. Chỉ apply tạo thư mục tài liệu."""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
import stat
import unicodedata

from . import repository
from .paths import checked_root, is_link, state_dir


def normalize(value):
    if not isinstance(value, str):
        raise ValueError("Cần đường dẫn dạng văn bản.")
    path = unicodedata.normalize("NFC", value.replace("\\", "/"))
    for name in path.split("/"):
        if (not name or name != name.strip() or name.endswith(".") or
                not name.isprintable() or re.search(r'[<>:"|?*]', name) or
                re.fullmatch(r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]",
                             name.split(".")[0].rstrip(), re.I)):
            raise ValueError("Dùng tên hợp lệ trên Windows và đường dẫn tương đối, ví dụ Học tập/AI.")
    return path


def ordered(items):
    return sorted(items, key=lambda x: tuple(p.casefold() for p in x.split("/")))


def add(items, path, note=""):
    """Thêm cả các cấp cha còn thiếu. Giữ cách viết hoa đã lưu."""
    result = dict(items)
    keys = {p.casefold(): p for p in items}
    parent = ""
    for part in normalize(path).split("/"):
        candidate = parent + "/" + part if parent else part
        parent = keys.get(candidate.casefold(), candidate)
        result.setdefault(parent, "")
    result[parent] = note.strip()
    return result


def remove(items, path):
    return {p: note for p, note in items.items() if p.casefold() != path.casefold()
            and not p.casefold().startswith(path.casefold() + "/")}


def validate(items):
    seen = set()
    for p in items:
        if normalize(p) != p or p.casefold() in seen or not isinstance(items[p], str):
            raise ValueError("Cấu trúc chứa tên trùng hoặc không hợp lệ.")
        if "/" in p and p.rsplit("/", 1)[0] not in items:
            raise ValueError("Thiếu thư mục cha.")
        seen.add(p.casefold())


def check(root):
    with repository.connect() as db:
        row = db.execute("SELECT path FROM roots WHERE active=1").fetchone()
    if row is None or Path(row[0]) != root or checked_root(root) != root:
        raise ValueError("Thư viện đã đổi. Đóng cửa sổ này và nhấn F5.")


@contextmanager
def store(root):
    check(root)
    db = sqlite3.connect(state_dir() / "folders.sqlite3")
    try:
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS folders(
                root TEXT NOT NULL, path TEXT NOT NULL, note TEXT NOT NULL,
                PRIMARY KEY(root, path))""")
            yield db
    finally:
        db.close()


def read(db, root):
    items = dict(db.execute("SELECT path,note FROM folders WHERE root=?", (str(root),)))
    validate(items)
    return items


def load(root):
    with store(root) as db:
        return read(db, root)


def save(root, items, previous):
    validate(items)
    with store(root) as db:
        db.execute("BEGIN IMMEDIATE")
        if read(db, root) != previous:
            raise ValueError("Cấu trúc đã được sửa ở cửa sổ khác. Hãy mở lại.")
        db.execute("DELETE FROM folders WHERE root=?", (str(root),))
        db.executemany("INSERT INTO folders VALUES(?,?,?)",
                       ((str(root), p, items[p]) for p in ordered(items)))


@dataclass(frozen=True)
class Plan:
    root: Path
    identity: tuple
    paths: tuple
    missing: tuple
    blocked: tuple


def inspect(root, path):
    target = root
    for part in normalize(path).split("/"):
        target = target / part
        if target == state_dir():
            return "blocked"
        try:
            info = target.lstat()
        except FileNotFoundError:
            return "missing"
        if is_link(info) or not stat.S_ISDIR(info.st_mode):
            return "blocked"
        if target.resolve(strict=True) != target:
            return "blocked"
    return "exists"


def preview(root, items):
    check(root)
    validate(items)
    info = root.stat()
    paths = tuple(ordered(items))
    states = [(p, inspect(root, p)) for p in paths]
    return Plan(root, (info.st_dev, info.st_ino), paths,
                tuple(p for p, s in states if s == "missing"),
                tuple(p for p, s in states if s == "blocked"))


def apply(plan):
    root = plan.root
    if plan.blocked or preview(root, load(root)) != plan:
        raise ValueError("Cấu trúc có xung đột hoặc đã thay đổi. Hãy xem trước lại.")
    created = 0
    try:
        for path in plan.missing:
            check(root)
            info = root.stat()
            if (info.st_dev, info.st_ino) != plan.identity or inspect(root, path) != "missing":
                raise ValueError("Đường dẫn đã thay đổi.")
            (root / path).mkdir()
            created += 1
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise RuntimeError(f"Đã tạo {created} thư mục trước khi dừng. Hãy kiểm tra lại. {exc}") from exc
    return created
