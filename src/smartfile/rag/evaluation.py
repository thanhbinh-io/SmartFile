"""Đánh giá trên bản sao hai tài liệu mẫu trong chỉ mục tạm của tiến trình CLI."""
import csv
from dataclasses import dataclass
import os
from pathlib import Path
import re
from shutil import copyfile
from tempfile import TemporaryDirectory
from time import perf_counter

from .. import service, vector_store
from . import answer, context

SAMPLES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "sprint4"
DOC, PDF = "BienBan.docx", "BaoCao.pdf"


@dataclass(frozen=True)
class Case:
    question: str
    file: str = ""
    expected: str = ""
    evidence: str = ""


CASES = (
    Case("Ai chịu trách nhiệm tổng hợp phản hồi?", DOC,
         "Nhóm kiểm thử chịu trách nhiệm tổng hợp phản hồi.", "Tổng hợp phản hồi Nhóm kiểm thử"),
    Case("Cuộc họp thống nhất kế hoạch gì?", DOC,
         "Cuộc họp thống nhất kế hoạch cải tiến tìm kiếm.", "kế hoạch cải tiến tìm kiếm"),
    Case("Nhóm ghi nhận phản hồi khi nào?", PDF,
         "Nhóm ghi nhận phản hồi sau buổi trình diễn.", "ghi nhận phản hồi sau buổi trình diễn"),
    Case("Doanh thu của dự án là bao nhiêu?"),
    Case("Ai là giám đốc dự án?"),
    Case("Nhóm kiểm thử có bao nhiêu thành viên?"),
)


def score(case, ctx, reply):
    names = [hit.path.name for hit in ctx.sources]
    if not names:
        raise RuntimeError("Không có nguồn để kiểm tra. Xem lại chỉ mục mẫu.")
    positive = bool(case.file)
    cited = tuple(int(i) for i in re.findall(r"\[S([0-9]+)\]", reply.text))
    valid = (bool(cited) and tuple(dict.fromkeys(cited)) == reply.refs
             and all(1 <= n <= len(names) for n in cited))
    grounded = positive and valid and all(
        names[n-1] == case.file and answer._norm(case.evidence) in answer._norm(ctx.sources[n-1].excerpt)
        for n in cited)
    text = re.sub(r"\[S[0-9]+\]", "", reply.text)
    # Tiêu đề trong PDF mẫu được ghép vào đầu câu khi trích xuất.
    matched = answer._key(text) == answer._key(case.expected)
    if case.file == PDF:
        matched |= answer._key(text) == answer._key(
            "SMARTFILE / TÀI LIỆU MẪU PDF 02 Kết quả kiểm thử " + case.expected)
    passed = (reply.answered and matched and grounded) if positive else not reply.answered
    return dict(question=case.question, expected_file=case.file, expected=case.expected,
                retrieved=" | ".join(names), top1=int(names[0] == case.file) if positive else "",
                hit=int(case.file in names) if positive else "", mode=reply.mode,
                response=reply.text, answered=int(reply.answered),
                citation_ok=int(grounded) if reply.answered else "", passed=int(passed))


def benchmark(folder, device, top_k):
    report = service.index(folder)
    if report.errors or report.notices or len(report.files) != 2:
        raise RuntimeError("Không đọc đủ hai tệp mẫu. Kiểm tra requirements-documents.txt.")
    vector_store.build(device=device)
    root, ready, pending, count = vector_store.status()
    if root != folder or (ready, pending, count) != (2, 0, 2):
        raise RuntimeError("Cần đúng hai đoạn mẫu Sprint 4 đã cập nhật.")
    rows = []
    for i, case in enumerate(CASES, 1):
        print(f"[{i}/{len(CASES)}] {case.question}", flush=True)
        start = perf_counter()
        ctx = context.build(case.question, top_k=top_k, device=device)
        if ctx.root != folder or len(ctx.sources) != top_k:
            raise RuntimeError("Ngữ cảnh mẫu không đầy đủ.")
        reply = answer.respond(ctx, device=device)
        row = score(case, ctx, reply)
        row.update(seconds=round(perf_counter() - start, 3), top_k=top_k)
        rows.append(row)
        print("  ", "Đạt" if row["passed"] else "Chưa đạt", "|", reply.mode)
    return rows


def isolated(device, top_k):
    previous = os.environ.get("LOCALAPPDATA")
    with TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        folder = base / "samples"
        folder.mkdir()
        for name in (DOC, PDF):
            copyfile(SAMPLES / name, folder / name)
        try:
            os.environ["LOCALAPPDATA"] = str(base / "state")
            return benchmark(folder, device, top_k)
        finally:
            if previous is None:
                os.environ.pop("LOCALAPPDATA", None)
            else:
                os.environ["LOCALAPPDATA"] = previous


def export(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "'" + v if isinstance(v, str) and v.lstrip().startswith(
                ("=", "+", "-", "@")) else v for k, v in row.items()})


def run(*, device, top_k, csv_file):
    if csv_file:
        path = Path(csv_file)
        if path.suffix.lower() != ".csv" or path.exists():
            raise ValueError("Chọn tên CSV mới. SmartFile không ghi đè tệp đã có.")
    rows = isolated(device, top_k)
    yes = [r for r in rows if r["expected_file"]]
    no = [r for r in rows if not r["expected_file"]]
    given = [r for r in rows if r["answered"]]
    for label, data, key in (("Đúng tệp đầu tiên", yes, "top1"),
                             (f"Đúng tệp trong Top-{top_k}", yes, "hit"),
                             ("Đúng đáp án và nguồn", yes, "passed"),
                             ("Dẫn đúng bằng chứng trong các câu đã trả lời", given, "citation_ok"),
                             ("Từ chối đúng khi thiếu dữ kiện", no, "passed")):
        value = f"{sum(r[key] for r in data)}/{len(data)}" if data else "Chưa có câu trả lời"
        print(label, "|", value)
    if csv_file:
        export(path, rows)
        print("Đã lưu", path)
