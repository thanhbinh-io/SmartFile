"""So sánh trên thư viện đang chọn. Chỉ chuyển các bản trùng đã được duyệt."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
import csv
import re
from . import folders, moves, repository
from .paths import checked_file, search_key


@dataclass(frozen=True)
class File:
    id: int
    path: Path
    rel: str
    size: int
    stamp: str
    text: str


@dataclass
class Report:
    root: Path
    groups: list
    pairs: list
    errors: list
    checked: int
    compared: int
    limited: bool

    @property
    def extra_bytes(self):
        return sum(g[0].size * (len(g)-1) for g in self.groups)


def shingles(text):
    words = re.findall(r'\w+', text.casefold())[:2000]
    return set(zip(words, words[1:], words[2:])) if len(words) >= 10 else set()


def scan(root, threshold=0.65):
    if not 0 < threshold <= 1:
        raise ValueError("Ngưỡng phải lớn hơn 0 và tối đa 1.")
    folders.check(root)
    with repository.connect() as db:
        rows = db.execute("""SELECT f.id,relative_path,size_bytes,modified_ns,
            substr(body_key,1,20000) AS text FROM files f JOIN roots r ON f.root_id=r.id
            WHERE r.active=1 AND r.path=? ORDER BY relative_path""", (str(root),)).fetchall()
    counts = Counter(r["size_bytes"] for r in rows)
    groups, samples, errors = defaultdict(list), [], []
    seen, identities = set(), set()
    limited = False
    for r in rows:
        rel, size = r["relative_path"], r["size_bytes"]
        try:
            path = checked_file(root, rel)
            st = path.stat()
            if (size, r["modified_ns"]) != (st.st_size, st.st_mtime_ns):
                raise ValueError("Cần quét lại")
            key = (st.st_dev, st.st_ino)
            if st.st_ino and key in identities:
                raise ValueError("Cùng tệp vật lý")
            identities.add(key)
            if not size:
                continue
            stamp = moves.fingerprint(path) if counts[size] > 1 else ""
            if stamp and path.stat().st_mtime_ns != st.st_mtime_ns:
                raise ValueError("Tệp vừa đổi")
            f = File(r["id"], path, rel, size, stamp, r["text"] or "")
            if stamp:
                digest = stamp.split("/")[-1]
                groups[size, digest].append(f)
                if digest in seen:
                    continue
                seen.add(digest)
            if len(samples) >= 200:
                limited |= bool(f.text)
            elif tokens := shingles(f.text):
                samples.append((f, tokens))
        except (ValueError, OSError) as exc:
            errors.append((rel, str(exc)))
    pairs = []
    for (a, x), (b, y) in combinations(samples, 2):
        if min(len(x), len(y)) < threshold * max(len(x), len(y)):
            continue
        common = len(x & y)
        score = common / (len(x) + len(y) - common)
        if score >= threshold:
            pairs.append((score, a, b))
    exact = [tuple(g) for g in groups.values() if len(g)>1]
    exact.sort(key=lambda g: -g[0].size*(len(g)-1))
    pairs.sort(key=lambda p: -p[0])
    folders.check(root)
    return Report(root, exact, pairs, errors, len(rows), len(samples), limited)


def plan(report, selected, directory):
    if not selected or directory not in folders.load(report.root):
        raise ValueError("Chọn bản trùng và một thư mục đã lưu trong Cấu trúc lưu trữ.")
    selected = set(selected)
    actions, names = [], set()
    for group in report.groups:
        chosen = [f for f in group if f.id in selected]
        if not chosen:
            continue
        if len(chosen) == len(group):
            raise ValueError("Cần giữ ít nhất một tệp tại chỗ trong mỗi nhóm.")
        keep = next(f for f in group if f.id not in selected)
        for f in chosen:
            target = report.root / directory / f.path.name
            key = search_key(str(target))
            if key in names or target.exists() or target.is_symlink():
                raise ValueError(f"Trùng tên đích {target}. Chọn thư mục khác hoặc giảm số tệp.")
            names.add(key)
            actions.append((moves.Move(report.root, f.id, f.rel, directory+"/"+f.path.name, f.stamp), keep))
    if len(actions) != len(selected):
        raise ValueError("Chỉ chuyển được tệp trùng hoàn toàn.")
    return tuple(actions)


def execute(actions):
    done = []
    for action, keep in actions:
        try:
            if (repository.lookup(keep.id) != (action.root, keep.rel)
                    or moves.fingerprint(checked_file(action.root, keep.rel)) != keep.stamp
                    or keep.stamp.split("/")[-1] != action.stamp.split("/")[-1]):
                raise ValueError("Bản giữ lại đã thay đổi.")
            done.append(moves.apply(action))
        except Exception as exc:
            raise RuntimeError(f"Đã chuyển {len(done)}/{len(actions)}. Dừng tại {action.old}. "
                               f"{exc} Kiểm tra Lịch sử di chuyển.") from exc
    return done


def export(report, path):
    def cell(s):
        return "'" + s if s.lstrip().startswith(("=", "+", "-", "@")) or s.startswith(("\t","\r","\n")) else s
    with Path(path).open("x", encoding="utf-8-sig", newline="") as fp:
        out = csv.writer(fp)
        out.writerow(["Loại", "Nhóm", "Tệp", "Byte", "So với", "Jaccard", "Ghi chú"])
        for i, group in enumerate(report.groups, 1):
            for f in group:
                out.writerow(["Trùng", i, cell(f.rel), f.size, "", "", ""])
        for score, a, b in report.pairs:
            out.writerow(["Gần giống", "", cell(a.rel), a.size, cell(b.rel), round(score,5), ""])
        for rel, error in report.errors:
            out.writerow(["Bỏ qua", "", cell(rel), "", "", "", cell(error)])
