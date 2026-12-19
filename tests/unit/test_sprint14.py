"""Hỏi đáp với nguồn giả lập, không yêu cầu tải mô hình."""
from contextlib import redirect_stdout, redirect_stderr
from dataclasses import replace
from io import StringIO
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / "src"), str(PROJECT / "scripts")]
import smartfile_cli
from smartfile.llm import local
from smartfile.rag import answer, context
from smartfile.retrieval.semantic import Hit


Q = "Ai chịu trách nhiệm tổng hợp phản hồi?"
TABLE = "Biên bản\nNhiệm vụ\nNgười phụ trách\nTổng hợp phản hồi\nNhóm kiểm thử"
BODY = "Nhóm ghi nhận phản hồi sau buổi trình diễn."


def sample(question, *texts):
    sources = tuple(Hit(19 + i, Path(f"file{i}.txt"), i + 1, text, .8, .7, .78)
                    for i, text in enumerate(texts))
    prompt = context._prompt(question, sources) if texts else ""
    return context.Context(PROJECT, sources, prompt, 150 if texts else 0, 2048, 0, 0, 0)


class QuestionAnswering(TestCase):
    def setUp(self):
        self.fresh = self.enterContext(patch.object(context, "_fresh", return_value=True))
        self.load = self.enterContext(patch.object(local, "LocalLLM"))
        self.llm = self.load.return_value
        self.llm.device = "cpu"
        self.set_draft("Sai nguồn [S99]")

    def set_draft(self, text, capped=False):
        self.llm.ask.return_value = local.Answer(text, 150, 21, .5, capped, 0)

    def cli(self, ctx, *args):
        buf = StringIO()
        with patch.object(sys, "argv", ["cli", "rag", "ask", Q, *args]), \
             patch.object(context, "build", return_value=ctx) as build, \
             redirect_stdout(buf), redirect_stderr(buf):
            code = smartfile_cli.main()
        return code, buf.getvalue(), build

    def test_table_second_source(self):
        r = answer.respond(sample(Q, BODY, TABLE))
        self.assertEqual(r.refs, (2,))
        self.load.assert_not_called()
        self.assertEqual(r.text, "Nhóm kiểm thử chịu trách nhiệm tổng hợp phản hồi. [S2]")

    def test_other_assignment_and_case(self):
        t = "Công việc\nNgười thực hiện\nDuyệt phiếu\nAn\nViết báo cáo\nLan"
        r = answer.respond(sample("AI phụ trách viết báo cáo?", t))
        self.assertEqual(r.text, "Lan chịu trách nhiệm viết báo cáo. [S1]")

    def test_missing_or_different_row(self):
        for table in [TABLE.rsplit("\n", 1)[0], TABLE.replace("Tổng hợp", "Duyệt")]:
            r = answer.respond(sample(Q, table))
            self.assertNotIn("chịu trách nhiệm", r.text)

    def test_conflicting_records(self):
        r = answer.respond(sample(Q, TABLE, TABLE.replace("Nhóm kiểm thử", "Nhóm thiết kế")))
        self.assertIn("khác nhau", r.text)
        self.assertEqual(r.refs, (1, 2))

    def test_no_sources(self):
        code, out, _ = self.cli(sample(Q), "--stats")
        self.assertEqual(code, 0)
        self.assertIn("Không có đoạn", out)
        self.load.assert_not_called()

    def test_missing_evidence(self):
        self.set_draft("Doanh thu 25 triệu đồng. [S1]")
        r = answer.respond(sample("Doanh thu của dự án là bao nhiêu?", BODY, TABLE))
        self.assertIn("Không đủ thông tin", r.text)
        self.assertNotIn("25", r.text)
        self.assertFalse(r.refs)

    def test_quote_and_model_options(self):
        self.set_draft(BODY + " [S2]")
        ctx = sample("Nhóm ghi nhận phản hồi khi nào?", "Tin khác", BODY)
        r = answer.respond(ctx, device="cpu", max_new_tokens=54)
        self.assertEqual(r.text, BODY + " [S2]")
        self.assertEqual(r.refs, (2,))
        self.load.assert_called_once_with(device="cpu")
        self.llm.ask.assert_called_once_with(ctx.prompt, system=context.SYSTEM, max_new_tokens=54)
        self.assertEqual((r.seconds, r.output_tokens), (.5, 21))

    def test_multiple_cited_lines(self):
        other = "Nhóm tổng hợp phản hồi vào thứ hai."
        self.set_draft(f"{BODY} [S1]\n{other} [S2]")
        r = answer.respond(sample("Phản hồi", BODY, other))
        self.assertEqual(r.refs, (1, 2))
        self.assertIn(other, r.text)

    def test_bad_drafts_are_not_presented_as_answers(self):
        ctx = sample("Phản hồi", BODY, "Đoạn khác.")
        for suffix in (" [S0]", " [S2]", " [S100]", " [S1] [S3]", " [S1]\nThêm chi tiết"):
            self.set_draft(BODY + suffix)
            self.assertNotIn(BODY, answer.respond(ctx).text)
        self.set_draft(BODY + " [S1]", capped=True)
        self.assertNotIn(BODY, answer.respond(ctx).text)

    def test_unique_exact_sentence_without_marker(self):
        self.set_draft(BODY)
        r = answer.respond(sample("Phản hồi", "Một tệp khác", BODY))
        self.assertEqual(r.text, BODY + " [S2]")
        self.assertIn("SmartFile", r.mode)
        ambiguous = answer.respond(sample("Phản hồi", BODY, "Đoạn khác. " + BODY))
        self.assertNotIn(BODY, ambiguous.text)

    def test_do_not_drop_negation(self):
        self.set_draft("Đạt yêu cầu. [S1]")
        r = answer.respond(sample("Yêu cầu", "Không đạt yêu cầu."))
        self.assertNotIn("Đạt yêu cầu", r.text)

    def test_stale_during_generation(self):
        self.fresh.return_value = False
        with self.assertRaisesRegex(RuntimeError, "thay đổi"):
            answer.respond(sample("Phản hồi", BODY))

    def test_tag_change(self):
        with patch.object(answer.repository, "matches", return_value=[]):
            with self.assertRaisesRegex(RuntimeError, "nhãn"):
                answer.respond(sample(Q, TABLE), tag=["Họp nhóm"])

    def test_inconsistent_context(self):
        ctx = sample(Q, TABLE)
        with self.assertRaises(ValueError):
            answer.respond(replace(ctx, prompt=ctx.prompt.replace("S1", "S3")))
        self.load.assert_not_called()

    def test_cli_filters_stats_and_safe_output(self):
        ctx = sample(Q, "\x1b[2J" + TABLE)
        with patch.object(answer.repository, "matches", return_value=[({"id": 19}, None)]):
            status, out, build = self.cli(ctx, "--tag", "Họp nhóm", "--ext", "docx",
                                          "--stats", "--show-prompt", "--top-k", "1")
        self.assertEqual(status, 0)
        self.assertIn("[S1] Tệp 19 | Đoạn 1", out)
        self.assertIn("Truy hồi", out)
        self.assertNotIn("\x1b", out)
        self.assertIn("Nhóm kiểm thử", out)
        opts = build.call_args.kwargs
        self.assertEqual((opts["ext"], opts["tag"], opts["top_k"]), (["docx"], ["Họp nhóm"], 1))

    def test_bad_limit_before_retrieval(self):
        code, out, build = self.cli(sample(Q), "--max-new-tokens", "513")
        self.assertNotEqual(code, 0)
        self.assertIn("--max-new-tokens", out)
        build.assert_not_called()
