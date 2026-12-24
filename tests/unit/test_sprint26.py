"""SmartFile 1.0.0. Kiểm tra ngoại tuyến trên thư mục tạm."""
from pathlib import Path
import sys
import os
from types import SimpleNamespace as N
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"src"))
from smartfile import release
from smartfile.rag import answer
from smartfile.gui import assistant


class Candidate(TestCase):
    def check(self, source, valid):
        for draft in (source + " [S1]", source, "[S1] " + source, "?"):
            result = answer._select("Nhóm gửi báo cáo khi nào?", [N(excerpt=source)],
                                    N(text=draft, capped=False))
            self.assertEqual(result[-1], valid, (source, draft, result))
            if valid:
                self.assertEqual(result[2], (1,))

    def test_month_folder(self):
        self.check("Nhóm gửi báo cáo vào thư mục lưu trữ có tên tháng 3.", False)

    def test_file_name(self):
        self.check("Nhóm gửi báo cáo vào tệp có tên ngày 12.", False)

    def test_actual_date(self):
        self.check("Nhóm gửi báo cáo vào ngày 12.", True)

    def test_plain_location(self):
        self.check("Nhóm gửi báo cáo vào thư mục lưu trữ.", False)

    def test_gpu_release(self):
        gpu = Mock()
        cache = {"auto": N(device="cuda:0")}
        with patch.dict(sys.modules, torch=N(cuda=gpu)):
            assistant.release_chat(cache)
        gpu.empty_cache.assert_called_once()
        self.assertFalse(cache)

    def test_cpu_release(self):
        gpu = Mock()
        with patch.dict(sys.modules, torch=N(cuda=gpu)):
            assistant.release_chat({"cpu": N(device="cpu")})
        gpu.empty_cache.assert_not_called()

    def test_cuda_unavailable(self):
        gpu = Mock()
        gpu.is_available.return_value = False
        with patch.dict(sys.modules, torch=N(cuda=gpu)):
            assistant.release_chat({"cuda": N(device="cuda")})
        gpu.empty_cache.assert_not_called()

    def test_model_choice(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ,LOCALAPPDATA=tmp), patch.object(sys,"frozen",True,create=True):
            path = Path(tmp).resolve()/"Mô hình"
            (path/"models--intfloat--multilingual-e5-small"/"snapshots").mkdir(parents=True)
            release.select_models(path)
            self.assertEqual(release.model_root(), path)
            with self.assertRaises(ValueError):
                release.select_models(tmp)
            self.assertEqual(release.model_root(), path)

    def test_source_cache(self):
        self.assertEqual(release.model_root(), ROOT/"models")

    def test_icon(self):
        self.assertEqual(release.ICON.read_bytes()[:4],bytes([0,0,1,0]))
        self.assertEqual(release.VERSION,"1.0.0")
