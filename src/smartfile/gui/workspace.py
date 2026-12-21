"""Dữ liệu cá nhân cho giao diện. Không lưu nội dung truy vấn khi người dùng chỉ gõ."""

from collections import Counter
from contextlib import contextmanager, closing
from dataclasses import dataclass
from pathlib import Path
import os
import shutil
import sqlite3
import subprocess
import time

from .. import repository, opener
from ..paths import state_dir


@dataclass(frozen=True)
class Preferences:
    dark: bool = False
    device: str = "auto"
    remember: bool = True
    monitor: bool = True


def settings(values=None):
    path = state_dir() / "desktop.sqlite3"
    if values is None and not path.exists():
        return Preferences()
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS preferences(id INTEGER PRIMARY KEY, dark, device, remember, monitor)"
        )
        if values is not None:
            if values.device not in ("auto", "cpu", "cuda"):
                raise ValueError("Thiết bị AI không hợp lệ.")
            db.execute(
                "INSERT OR REPLACE INTO preferences VALUES(1,?,?,?,?)",
                (values.dark, values.device, values.remember, values.monitor),
            )
        row = db.execute("SELECT dark,device,remember,monitor FROM preferences WHERE id=1").fetchone()
        return Preferences(bool(row[0]), row[1], bool(row[2]), bool(row[3])) if row else Preferences()


@contextmanager
def session(root, write=False):
    with repository.connect() as db:
        setup = db.execute("""SELECT count(*) FROM sqlite_master WHERE type='table'
                              AND name IN ('desktop_items','desktop_queries')""").fetchone()[0] < 2
        db.execute("BEGIN IMMEDIATE" if write or setup else "BEGIN")
        row = db.execute("SELECT id,path FROM roots WHERE active=1").fetchone()
        if not row or Path(row[1]) != root:
            raise ValueError("Thư viện đã thay đổi. Nhấn F5 để tải lại.")
        if setup:
            db.execute("""CREATE TABLE IF NOT EXISTS desktop_items(
                file_id INTEGER PRIMARY KEY REFERENCES files(id) ON DELETE CASCADE,
                favorite INTEGER DEFAULT 0, opened INTEGER)""")
            db.execute("""CREATE TABLE IF NOT EXISTS desktop_queries(id INTEGER PRIMARY KEY,
                root_id REFERENCES roots(id) ON DELETE CASCADE, query TEXT, mode TEXT,
                UNIQUE(root_id,query,mode))""")
        yield db, row[0]


def mark(root, hit, opened=False):
    with session(root, True) as (db, rid):
        row = db.execute(
            "SELECT relative_path FROM files WHERE root_id=? AND id=?", (rid, hit.id)
        ).fetchone()
        if not row or root / row[0] != hit.path:
            raise ValueError("Tệp đã thay đổi. Hãy tải lại.")
        db.execute("INSERT OR IGNORE INTO desktop_items(file_id) VALUES(?)", (hit.id,))
        if opened:
            db.execute("UPDATE desktop_items SET opened=? WHERE file_id=?", (time.time_ns(), hit.id))
            db.execute(
                """UPDATE desktop_items SET opened=NULL WHERE file_id IN (
                SELECT file_id FROM desktop_items JOIN files f ON f.id=file_id
                WHERE f.root_id=? AND opened IS NOT NULL ORDER BY opened DESC LIMIT -1 OFFSET 50)""",
                (rid,),
            )
        else:
            db.execute("UPDATE desktop_items SET favorite=1-favorite WHERE file_id=?", (hit.id,))
        return bool(
            db.execute("SELECT favorite FROM desktop_items WHERE file_id=?", (hit.id,)).fetchone()[0]
        )


def note_open(root, hit):
    if hit.path.suffix.lower() in opener.DOCUMENTS and settings().remember:
        mark(root, hit, True)


def remember(root, query, mode):
    query = query.strip()
    if query and settings().remember:
        with session(root, True) as (db, rid):
            db.execute(
                "INSERT OR REPLACE INTO desktop_queries(root_id,query,mode) VALUES(?,?,?)",
                (rid, query, mode),
            )
            db.execute(
                """DELETE FROM desktop_queries WHERE root_id=? AND id NOT IN
                (SELECT id FROM desktop_queries WHERE root_id=? ORDER BY id DESC LIMIT 30)""",
                (rid, rid),
            )


def history(root):
    with session(root) as (db, rid):
        return [
            tuple(r)
            for r in db.execute(
                "SELECT query,mode FROM desktop_queries WHERE root_id=? ORDER BY id DESC", (rid,)
            )
        ]


def forget(root):
    with session(root, True) as (db, rid):
        db.execute("DELETE FROM desktop_queries WHERE root_id=?", (rid,))
        db.execute(
            "UPDATE desktop_items SET opened=NULL WHERE file_id IN (SELECT id FROM files WHERE root_id=?)",
            (rid,),
        )


def lists(root):
    with session(root) as (db, rid):
        data = db.execute(
            """SELECT file_id,favorite,opened FROM desktop_items JOIN files ON files.id=file_id
                        WHERE root_id=? ORDER BY opened DESC""",
            (rid,),
        ).fetchall()
    return {r[0] for r in data if r[1]}, {r[0]: r[2] for r in data if r[2]}


@dataclass(frozen=True)
class Stats:
    count: int
    size: int
    readable: int
    favorites: int
    formats: tuple
    latest: tuple


def stats(root):
    counts = Counter()
    size = readable = favorites = 0
    with session(root) as (db, rid):
        for path, n, state, fav in db.execute(
            """SELECT relative_path,size_bytes,read_state,favorite
                FROM files LEFT JOIN desktop_items ON files.id=file_id WHERE root_id=?""",
            (rid,),
        ):
            suffix = Path(path).suffix[1:].upper()
            counts[suffix if 0 < len(suffix) <= 8 else "Khác"] += 1
            size += n
            readable += state == "ready"
            favorites += bool(fav)
        latest = tuple(
            tuple(r)
            for r in db.execute(
                """SELECT id,relative_path,size_bytes,modified_ns FROM files
                WHERE root_id=? ORDER BY modified_ns DESC, relative_path LIMIT 6""",
                (rid,),
            )
        )
    top = [(k, n) for k, n in counts.most_common() if k != "Khác"][:4]
    total = sum(counts.values())
    rest = total - sum(n for _, n in top)
    if rest:
        top.append(("Khác", rest))
    return Stats(total, size, readable, favorites, tuple(top), latest)


def quick(root, query):
    with session(root) as (db, rid):
        key = repository.search_key(query.strip())
        return [
            tuple(row)
            for row in db.execute(
                """SELECT id,relative_path FROM files
            WHERE root_id=? AND instr(path_key,?)>0
            ORDER BY (name_key=?) DESC,(instr(name_key,?)=1) DESC,modified_ns DESC LIMIT 20""",
                (rid, key, key, key),
            )
        ]


def gpu():
    if os.name == "nt":
        system = Path(os.environ.get("SystemRoot", r"C:\Windows"))
        paths = [
            system / "System32/nvidia-smi.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
            / "NVIDIA Corporation/NVSMI/nvidia-smi.exe",
        ]
        exe = next((p for p in paths if p.is_file()), None)
    else:
        exe = shutil.which("nvidia-smi")
    if exe:
        result = subprocess.run(
            [
                str(exe),
                "--query-gpu=utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits",
                "-i",
                "0",
            ],
            text=True,
            capture_output=True,
            check=True,
            timeout=3,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        util, used, total = map(int, result.stdout.strip().split(","))
        return f"GPU  {util}%     VRAM  {used / 1024:.1f}/{total / 1024:.1f} GiB"
    return "GPU  —"


def resources():
    try:
        import psutil

        mem = psutil.virtual_memory()
        ram = f"RAM  {mem.percent:.0f}%"
    except (ImportError, OSError, RuntimeError):
        ram = "RAM  —"
    try:
        graphics = gpu()
    except (OSError, ValueError, subprocess.SubprocessError):
        graphics = "GPU  —"
    return ram + "     " + graphics
