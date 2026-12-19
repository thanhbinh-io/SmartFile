"""Kiểm tra phép chấm và cách ly dữ liệu, không nạp mô hình."""
import csv
from io import StringIO
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from contextlib import redirect_stdout

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / "src"), str(PROJECT / "scripts")]
import smartfile_cli
from smartfile.rag import answer, context, evaluation as ev
from smartfile.retrieval.semantic import Hit


class EvaluationTests(TestCase):
    def setUp(self):
        self.case = ev.CASES[0]
        sources = (Hit(7, Path(ev.PDF), 1, "Tài liệu", .8, .8, .8),
                   Hit(8, Path(ev.DOC), 1, self.case.evidence, .7, .7, .7))
        self.ctx = context.Context(PROJECT, sources, "", 0, 2048, 0, 0, 0)
        self.tmp = Path(self.enterContext(TemporaryDirectory()))

    def score(self, text, refs=(2,)):
        return ev.score(self.case, self.ctx, answer.Reply("Bảng", text, refs, answered=True))

    def test_rank_and_answer_separate(self):
        row = self.score(self.case.expected + " [S2]")
        self.assertEqual((row["top1"], row["hit"], row["passed"]), (0, 1, 1))

    def test_bad_citations(self):
        for n in (0, 1, 3):
            row = self.score(self.case.expected + f" [S{n}]", (n,))
            self.assertFalse(row["passed"])
        self.assertFalse(self.score(self.case.expected + " [S2]", (1,))["passed"])
        self.assertFalse(self.score(self.case.expected, ())["passed"])

    def test_bad_answer_good_source(self):
        row = self.score("Nhóm khác. [S2]")
        self.assertTrue(row["citation_ok"])
        self.assertFalse(row["passed"])

    def test_abstention(self):
        r = answer.Reply("Chưa biết", "Chưa biết")
        self.assertTrue(ev.score(ev.CASES[-1], self.ctx, r)["passed"])
        self.assertFalse(ev.score(self.case, self.ctx, r)["passed"])
        r = answer.Reply("Trả lời", "10", answered=True)
        self.assertFalse(ev.score(ev.CASES[-1], self.ctx, r)["passed"])

    def test_empty_retrieval_not_a_success(self):
        empty = context.Context(PROJECT, (), "", 0, 2048, 0, 0, 0)
        with self.assertRaises(RuntimeError):
            ev.score(ev.CASES[-1], empty, answer.Reply("", ""))

    def test_quantity_guard(self):
        q = "Nhóm kiểm thử có bao nhiêu thành viên?"
        self.assertFalse(answer._relevant(q, "Nhóm kiểm thử có thành viên mới."))
        self.assertTrue(answer._relevant(q, "Nhóm kiểm thử có 12 thành viên."))

    def test_restores_state_after_exception(self):
        def fail(folder, device, top_k):
            self.assertNotEqual(os.environ["LOCALAPPDATA"], "old")
            self.assertEqual({p.name for p in folder.iterdir()}, {ev.DOC, ev.PDF})
            raise RuntimeError("test")
        with patch.dict(os.environ, LOCALAPPDATA="old"), patch.object(ev, "benchmark", fail):
            with self.assertRaises(RuntimeError):
                ev.isolated("auto", 2)
            self.assertEqual(os.environ["LOCALAPPDATA"], "old")

    def test_csv_and_overwrite(self):
        path = self.tmp / "out" / "test.csv"
        ev.export(path, [dict(q="Họp nhóm", reply="=12+3")])
        with path.open(encoding="utf-8-sig", newline="") as f:
            self.assertEqual(next(csv.DictReader(f)), {"q": "Họp nhóm", "reply": "'=12+3"})
        with patch.object(ev, "isolated") as run, self.assertRaises(ValueError):
            ev.run(device="cpu", top_k=1, csv_file=path)
        run.assert_not_called()

    def test_cli(self):
        argv = ["cli", "rag", "evaluate", "--device", "cpu", "--top-k", "1"]
        with patch.object(sys, "argv", argv), patch.object(ev, "run") as run, redirect_stdout(StringIO()):
            self.assertEqual(smartfile_cli.main(), 0)
        run.assert_called_once_with(device="cpu", top_k=1, csv_file=None)
