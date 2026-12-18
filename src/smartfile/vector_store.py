"""Kho vector cục bộ. Chỉ xử lý nội dung đã đọc trong thư mục đang chọn."""
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
import struct

from . import repository
from .embeddings import chunking, e5

PROFILE = (f"{e5.MODEL_ID}@{e5.REVISION}|mean-l2-f32le:{e5.DIMENSION}|"
           f"paragraph-v1:{chunking.TOKEN_LIMIT}:{chunking.CHAR_LIMIT}:{chunking.OVERLAP}")
VECTOR = struct.Struct(f"<{e5.DIMENSION}f")
SCHEMA = f"""
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS vector_docs(
    file_id INTEGER PRIMARY KEY REFERENCES files(id) ON DELETE CASCADE,
    profile TEXT NOT NULL,
    dirty INTEGER NOT NULL DEFAULT 0 CHECK(dirty IN (0,1))
);
CREATE TABLE IF NOT EXISTS vector_chunks(
    file_id INTEGER NOT NULL REFERENCES vector_docs(file_id) ON DELETE CASCADE,
    ordinal INTEGER NOT NULL CHECK(ordinal > 0),
    start_char INTEGER NOT NULL CHECK(start_char >= 0),
    end_char INTEGER NOT NULL CHECK(end_char > start_char),
    tokens INTEGER NOT NULL CHECK(tokens > 0),
    digest BLOB NOT NULL CHECK(length(digest)=32),
    embedding BLOB NOT NULL CHECK(length(embedding)={VECTOR.size}),
    PRIMARY KEY(file_id,ordinal)
);
CREATE TRIGGER IF NOT EXISTS invalidate_vectors AFTER UPDATE OF body, read_state ON files
WHEN OLD.body IS NOT NEW.body OR OLD.read_state IS NOT NEW.read_state
BEGIN
    DELETE FROM vector_docs WHERE file_id=NEW.id AND NEW.read_state <> 'ready';
    UPDATE vector_docs SET dirty=1 WHERE file_id=NEW.id;
END;
COMMIT;
"""


@dataclass
class BuildReport:
    root: Path
    updated: int = 0
    unchanged: int = 0
    encoded: int = 0
    reused: int = 0


def _root(db):
    row = db.execute("SELECT id,path FROM roots WHERE active=1").fetchone()
    if row is None:
        raise ValueError("Hãy chạy scan trước.")
    return row["id"], Path(row["path"])


def _exists(db):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='vector_docs'").fetchone()


def _ready(db, rid):
    return dict(db.execute("""
        SELECT f.id, count(c.ordinal) FROM files f
        JOIN vector_docs d ON d.file_id=f.id AND d.dirty=0 AND d.profile=?
        LEFT JOIN vector_chunks c ON c.file_id=f.id
        WHERE f.root_id=? AND f.read_state='ready' GROUP BY f.id
    """, (PROFILE, rid))) if _exists(db) else {}


def status():
    with repository.connect() as db:
        db.execute("BEGIN")
        rid, root = _root(db)
        ready = _ready(db, rid)
        files = db.execute("SELECT count(*) FROM files WHERE root_id=? AND read_state='ready'",
                           (rid,)).fetchone()[0]
        return root, files, files - len(ready), sum(ready.values())


def unpack(blob):
    values = VECTOR.unpack(blob)
    norm2 = sum(x * x for x in values)
    if not isfinite(norm2) or abs(norm2 - 1) > 0.002:
        raise ValueError("Vector không hợp lệ. Hãy chạy vector build --rebuild.")
    return values


def _pack(values):
    if len(values) != e5.DIMENSION:
        raise ValueError("Sai số chiều vector.")
    blob = VECTOR.pack(*values)
    unpack(blob)
    return blob


def _load(device):
    directory = e5.model_directory(Path(__file__).resolve().parents[2] / "models")
    return e5.E5Encoder(directory, device)


def _save(db, root, file_id, body, chunks, cache):
    # Chỉ khóa ghi sau khi đã tính vector. Watch có thể cập nhật trong lúc tính.
    db.execute("BEGIN IMMEDIATE")
    current = db.execute("SELECT body FROM files WHERE id=? AND root_id=? AND read_state='ready'",
                         (file_id, root[0])).fetchone()
    if _root(db) != root or current is None or current[0] != body:
        raise RuntimeError("Chỉ mục đã thay đổi trong khi mã hóa. Hãy chạy lại vector build.")
    db.execute("DELETE FROM vector_docs WHERE file_id=?", (file_id,))
    db.execute("INSERT INTO vector_docs(file_id,profile) VALUES (?,?)", (file_id, PROFILE))
    db.executemany("""
        INSERT INTO vector_chunks(file_id,ordinal,start_char,end_char,tokens,digest,embedding)
        VALUES (?,?,?,?,?,?,?)
    """, ((file_id, i, c.start, c.end, c.tokens, c.digest, cache[c.digest])
          for i, c in enumerate(chunks, 1)))
    db.commit()


def build(device="auto", *, rebuild=False):
    encoder = None
    with repository.connect() as db:
        db.executescript(SCHEMA)
        db.execute("BEGIN")
        root = _root(db)
        report = BuildReport(root[1])
        ready = {} if rebuild else _ready(db, root[0])
        ids = [r[0] for r in db.execute(
            "SELECT id FROM files WHERE root_id=? AND read_state='ready' ORDER BY id", (root[0],))]
        db.commit()
        for file_id in ids:
            if file_id in ready:
                report.unchanged += 1
                report.reused += ready[file_id]
                continue
            db.execute("BEGIN")
            row = db.execute("SELECT body FROM files WHERE id=? AND read_state='ready'",
                             (file_id,)).fetchone()
            if _root(db) != root or row is None:
                raise RuntimeError("Thư mục hoặc tệp đã đổi. Hãy chạy lại vector build.")
            body = row[0]
            cache = {} if rebuild else dict(db.execute("""
                SELECT c.digest,c.embedding FROM vector_chunks c
                JOIN vector_docs d ON c.file_id=d.file_id
                WHERE c.file_id=? AND d.profile=?
            """, (file_id, PROFILE)))
            db.commit()
            chunks = []
            if body.strip():
                if encoder is None:
                    encoder = _load(device)
                chunks = list(chunking.split(body, encoder.tokenizer))
            missing = {c.digest: c for c in chunks if c.digest not in cache}
            todo = list(missing.values())
            for pos in range(0, len(todo), 4):
                batch = todo[pos:pos + 4]
                vectors = encoder.encode_passages([body[c.start:c.end] for c in batch])
                for c, values in zip(batch, vectors.tolist(), strict=True):
                    cache[c.digest] = _pack(values)
            _save(db, root, file_id, body, chunks, cache)
            report.updated += 1
            report.encoded += len(todo)
            report.reused += len(chunks) - len(todo)
        if _root(db) != root:
            raise RuntimeError("Đã đổi thư mục. Hãy kiểm tra lại vector status.")
        return report


def passages(file_id=None):
    """Đọc theo thứ tự ổn định, loại tệp đã đổi và vector khác phiên bản."""
    with repository.connect() as db:
        db.execute("BEGIN")
        rid, root = _root(db)
        if not _exists(db):
            raise ValueError("Chưa có kho vector. Hãy chạy vector build.")
        rows = db.execute("""
            SELECT f.id,f.relative_path,c.ordinal,c.tokens,c.embedding,
                   substr(f.body,c.start_char+1,c.end_char-c.start_char) AS excerpt
            FROM vector_docs d JOIN files f ON f.id=d.file_id
            JOIN vector_chunks c ON c.file_id=f.id
            WHERE f.root_id=? AND f.read_state='ready' AND d.profile=? AND d.dirty=0
              AND (? IS NULL OR f.id=?)
            ORDER BY f.id,c.ordinal
        """, (rid, PROFILE, file_id, file_id))
        for row in rows:
            yield (row["id"], root / row["relative_path"], row["ordinal"],
                   row["tokens"], row["excerpt"], unpack(row["embedding"]))
