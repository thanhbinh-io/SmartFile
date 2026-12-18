"""Thử CLI, cache và quy trình sinh trong bộ nhớ, không cần tải Qwen."""
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

PROJECT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(PROJECT / "src"), str(PROJECT / "scripts")]
import smartfile_cli
from smartfile.llm import local


def cli(*args):
    out, err = StringIO(), StringIO()
    with patch.object(sys, "argv", ["smartfile_cli.py", "llm", *args]), redirect_stdout(out), redirect_stderr(err):
        code = smartfile_cli.main()
    return code, out.getvalue(), err.getvalue()


class LocalTests(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(local, "CACHE", root))
        self.enterContext(patch.object(local, "WEIGHT_BYTES", 3))
        self.base = root / "models--Qwen--Qwen2.5-0.5B-Instruct"
        self.folder = self.base / "snapshots" / ("a" * 40)

    def populate(self):
        self.folder.mkdir(parents=True)
        for f in local.REQUIRED:
            (self.folder / f).write_bytes(b"abc")

    def test_missing_no_download(self):
        with patch.object(local, "download") as download:
            self.assertIn("llm download", cli("status")[1])
            code, _, err = cli("ask", "xin chào")
            self.assertEqual(code, 2)
            self.assertIn("llm download", err)
            download.assert_not_called()
        self.assertFalse(self.base.exists())

    def test_notebook_cache(self):
        self.populate()
        self.assertEqual(local.download(), self.folder)
        self.assertIn("Đã tìm thấy", cli("status")[1])
        (self.folder / local.WEIGHTS).write_bytes(b"x")
        self.assertIsNone(local.cached())

    @skipUnless(find_spec("huggingface_hub"), "Cần thư viện HF")
    def test_explicit_download(self):
        def fetch(**args):
            self.assertEqual(args["revision"], local.REVISION)
            self.assertEqual(args["repo_id"], local.MODEL_ID)
            folder = self.folder.parent / local.REVISION
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / args["filename"]
            path.write_bytes(b"abc")
            return str(path)
        with patch("huggingface_hub.hf_hub_download", side_effect=fetch) as fetcher:
            self.assertEqual(cli("download")[0], 0)
            self.assertEqual(fetcher.call_count, len(local.FILES))
            self.assertEqual(local.cached().name, local.REVISION)

    def test_input_errors_before_model_load(self):
        with patch.object(local, "LocalLLM") as model:
            self.assertEqual(cli("ask", "  ")[0], 2)
            self.assertEqual(cli("ask", "abc", "--max-new-tokens", "0")[0], 2)
            self.assertEqual(cli("chat", "--max-new-tokens", "513")[0], 2)
            model.assert_not_called()

    def test_chat_load_once_clear_and_exit(self):
        histories = []
        def respond(q, history, max_new_tokens):
            histories.append(list(history))
            return local.Answer("abc", 4, 1, .1, False, len(history))
        with patch.object(local, "LocalLLM") as load, patch("builtins.input", side_effect=[
                "1", "2", "3", "4", "5", "/clear", "6", "/exit"]):
            load.return_value.ask.side_effect = respond
            code, _, _ = cli("chat", "--device", "cpu")
            self.assertEqual(code, 0)
            load.assert_called_once_with(device="cpu")
        self.assertEqual([len(h) for h in histories], [0, 1, 2, 3, 3, 0])
        self.assertEqual(histories[4][0], ("2", "abc"))

    def test_stats_and_terminal_controls(self):
        with patch.object(local, "LocalLLM") as load:
            load.return_value.ask.return_value = local.Answer("X\x1b[2J", 7, 2, .1, True, 0)
            code, out, err = cli("ask", "A", "--stats")
            self.assertEqual(code, 0)
            self.assertIn("Token vào: 7", out)
            self.assertNotIn("\x1b", out)
            self.assertIn("giới hạn", err)


@skipUnless(find_spec("torch"), "Cần PyTorch")
class InferenceTests(TestCase):
    def setUp(self):
        import torch
        self.llm = local.LocalLLM.__new__(local.LocalLLM)
        self.llm.device = "cpu"
        self.llm.model = Mock()
        self.llm.model.config.max_position_embeddings = 32768
        self.llm.tokenizer = Mock()
        self.llm.tokenizer.eos_token_id = 9
        self.llm.tokenizer.pad_token_id = 0
        self.llm.tokenizer.decode.return_value = " Đáp án "
        self.llm.tokenizer.apply_chat_template.side_effect = lambda msgs, **kw: len(msgs)
        class Batch(dict):
            def to(self, device):
                return self
        def tokenize(count, **kw):
            ids = torch.arange(count).unsqueeze(0)
            return Batch(input_ids=ids, attention_mask=torch.ones_like(ids))
        self.llm.tokenizer.side_effect = tokenize
        self.llm.model.generate.return_value = torch.tensor([[0, 1, 8, 9]])

    def test_only_new_tokens(self):
        reply = self.llm.ask("Xin chào", max_new_tokens=2)
        self.assertEqual(reply.text, "Đáp án")
        self.assertEqual((reply.input_tokens, reply.output_tokens, reply.capped), (2, 2, False))
        self.llm.tokenizer.decode.assert_called_once_with([8, 9], skip_special_tokens=True)
        args = self.llm.model.generate.call_args.kwargs
        self.assertFalse(args["do_sample"])
        self.assertEqual(args["max_new_tokens"], 2)
        self.assertTrue(self.llm.tokenizer.apply_chat_template.call_args.kwargs["add_generation_prompt"])

    def test_empty_response_and_cap(self):
        import torch
        self.llm.model.generate.return_value = torch.tensor([[0, 1, 8]])
        self.assertTrue(self.llm.ask("A", max_new_tokens=1).capped)
        self.llm.tokenizer.decode.return_value = ""
        with self.assertRaises(RuntimeError):
            self.llm.ask("A")

    def test_drop_whole_oldest_turn(self):
        with patch.object(local, "MAX_INPUT", 4):
            _, used = self.llm._inputs("new", [("a", "b"), ("c", "d")], 3, "system")
        self.assertEqual(used, 1)
        messages = self.llm.tokenizer.apply_chat_template.call_args.args[0]
        self.assertEqual([m["content"] for m in messages], ["system", "c", "d", "new"])

    def test_oversize_never_generates(self):
        with patch.object(local, "MAX_INPUT", 1), self.assertRaisesRegex(ValueError, "quá dài"):
            self.llm.ask("A")
        self.llm.model.generate.assert_not_called()

    def test_out_of_memory(self):
        import torch
        self.llm.model.generate.side_effect = torch.cuda.OutOfMemoryError()
        with self.assertRaisesRegex(RuntimeError, "device cpu"):
            self.llm.ask("A")
