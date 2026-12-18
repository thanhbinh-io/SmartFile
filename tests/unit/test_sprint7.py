"""Kiểm tra xử lý embedding bằng dữ liệu giả lập, không tải mô hình."""
from importlib.util import find_spec
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from smartfile.embeddings.e5 import E5Encoder, MODEL_FILES, model_directory, pool, prepare
from embedding_demo import rank


class TextTests(TestCase):
    def test_prefix_and_unicode(self):
        self.assertEqual(prepare("  ho\u0323p ", query=True), "query: họp")
        self.assertEqual(prepare("văn bản", query=False), "passage: văn bản")

    def test_empty(self):
        for query in (True, False):
            with self.assertRaises(ValueError):
                prepare(" \n ", query=query)

    @skipUnless(find_spec("huggingface_hub"), "Cần huggingface_hub")
    def test_local_by_default(self):
        with TemporaryDirectory() as tmp:
            cache = Path(tmp)
            with patch("huggingface_hub.hf_hub_download", return_value=str(cache / "file")) as fetch:
                self.assertEqual(model_directory(cache), cache)
                self.assertEqual([c.kwargs["filename"] for c in fetch.call_args_list], list(MODEL_FILES))
                self.assertTrue(all(c.kwargs["local_files_only"] for c in fetch.call_args_list))
                fetch.reset_mock()
                model_directory(cache, download=True)
                self.assertFalse(fetch.call_args.kwargs["local_files_only"])


@skipUnless(find_spec("torch"), "Cần PyTorch")
class VectorTests(TestCase):
    def test_mask_and_unit_length(self):
        import torch
        hidden = torch.tensor([[[4., 0.], [0., 3.], [999., 999.]], [[0., -2.], [0., 3.], [1., 1.]]])
        output = pool(hidden, torch.tensor([[1, 1, 0], [1, 0, 0]]))
        torch.testing.assert_close(output, torch.tensor([[.8, .6], [0., -1.]]))

    def test_limit_including_special_tokens(self):
        import torch
        encoder = E5Encoder.__new__(E5Encoder)
        encoder.tokenizer = Mock(return_value={"input_ids": torch.zeros(1, 513)})
        with self.assertRaisesRegex(ValueError, "512"):
            encoder.encode_query("dài")

    def test_batches_preserve_order(self):
        import torch
        encoder = E5Encoder.__new__(E5Encoder)
        encoder._encode = Mock(side_effect=[torch.tensor([[1], [2]]), torch.tensor([[3]])])
        self.assertEqual(encoder.encode_passages(["a", "b", "c"], 2).tolist(), [[1], [2], [3]])
        self.assertEqual(encoder._encode.call_args.args[0], ["passage: c"])
        with self.assertRaises(ValueError):
            encoder.encode_passages([])

    def test_rank_by_body_not_title(self):
        import torch
        encoder = Mock()
        encoder.encode_query.return_value = torch.tensor([1., 0.])
        encoder.encode_passages.return_value = torch.tensor([[0., 1.], [1., 0.], [0., -1.]])
        samples = [("a", "một"), ("b", "hai"), ("c", "ba")]
        results = rank(encoder, "tìm", samples)
        encoder.encode_passages.assert_called_once_with(["một", "hai", "ba"])
        self.assertEqual([s[0] for _, s in results], ["b", "a", "c"])
