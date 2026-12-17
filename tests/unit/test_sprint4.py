"""Đọc tài liệu mẫu bằng thư viện thật, chỉ ghi vào thư mục tạm."""
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from docx import Document
from pypdf import PdfWriter

PROJECT = Path(__file__).resolve().parents[2]
SAMPLES = PROJECT / "tests" / "fixtures" / "sprint4"
sys.path.insert(0, str(PROJECT / "src"))
from smartfile import service
from smartfile.watcher import sync


class DocumentTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(base / "state")}))
        self.root = base / "samples"
        self.root.mkdir()
        self.pdf = self.root / "Báo cáo.PDF"
        self.word = self.root / "Biên bản.DOCX"

    def test_pdf_page_two_and_word_table(self):
        shutil.copyfile(SAMPLES / "BaoCao.pdf", self.pdf)
        shutil.copyfile(SAMPLES / "BienBan.docx", self.word)
        report = service.index(self.root)
        self.assertFalse(report.errors or report.notices)
        hits = service.find("PHẢN HỒI")
        self.assertEqual({h.path for h in hits}, {self.pdf, self.word})
        self.assertTrue(all("phản hồi" in h.snippet for h in hits))
        self.assertEqual(service.find("buổi trình diễn")[0].path, self.pdf)
        self.assertEqual(service.find("kế hoạch cải tiến")[0].path, self.word)

    def test_docx_merges_and_nested_table(self):
        d = Document()
        t = d.add_table(rows=1, cols=2)
        cell = t.cell(0, 0).merge(t.cell(0, 1))
        cell.text = "Kho tài liệu"
        cell.add_table(rows=1, cols=1).cell(0, 0).text = "Kế hoạch tuần bốn"
        d.save(self.word)
        service.index(self.root)
        hit, = service.find("kế hoạch tuần bốn")
        self.assertEqual(hit.snippet.count("Kho tài liệu"), 1)

    def test_pdf_without_text(self):
        writer = PdfWriter()
        writer.add_blank_page(width=300, height=300)
        writer.write(str(self.pdf))
        report = service.index(self.root)
        self.assertIn("OCR", report.notices[self.pdf.name])
        self.assertEqual(service.find("báo cáo")[0].kind, "name")
        self.assertFalse(report.errors)

    def test_encrypted_pdf(self):
        writer = PdfWriter()
        writer.add_blank_page(width=300, height=300)
        writer.encrypt("temporary-test-password")
        writer.write(str(self.pdf))
        report = service.index(self.root)
        self.assertIn("mã hóa", report.notices[self.pdf.name])
        self.assertEqual(len(service.find(".pdf")), 1)

    def test_broken_documents_do_not_block_txt(self):
        self.pdf.write_bytes(b"invalid")
        self.word.write_bytes(b"bad zip")
        (self.root / "ok.txt").write_text("vẫn tìm thấy", encoding="utf-8")
        report = service.index(self.root)
        self.assertEqual(len(report.notices), 2)
        self.assertEqual(len(service.find("vẫn tìm thấy")), 1)
        self.assertEqual(len(service.find("Biên bản")), 1)

    def test_watch_replaces_body_and_clears_stale_content(self):
        shutil.copyfile(SAMPLES / "BienBan.docx", self.word)
        service.index(self.root)
        first, = service.find("phản hồi")
        d = Document()
        d.add_paragraph("Nội dung thay thế")
        d.save(self.word)
        sync(self.root, {self.word.name})
        self.assertEqual(service.find("phản hồi"), [])
        self.assertEqual(service.find("thay thế")[0].id, first.id)
        self.word.write_bytes(b"broken")
        report = sync(self.root, {self.word.name})
        self.assertIn(self.word.name, report.notices)
        self.assertEqual(service.find("thay thế"), [])
        self.assertEqual(service.find("Biên bản")[0].id, first.id)

    def test_missing_dependency(self):
        shutil.copyfile(SAMPLES / "BaoCao.pdf", self.pdf)
        with patch.dict(sys.modules, {"pypdf": None}):
            report = service.index(self.root)
        self.assertIn("pip install", report.notices[self.pdf.name])
        self.assertEqual(service.find("phản hồi"), [])

    def test_legacy_word_and_office_lock_file(self):
        for name in ["old.doc", "~$note.docx"]:
            shutil.copyfile(SAMPLES / "BienBan.docx", self.root / name)
        report = service.index(self.root)
        self.assertFalse(report.notices)
        self.assertEqual(len(service.find(".doc")), 2)
        self.assertFalse(service.find("phản hồi"))

    def test_mixed_pdf(self):
        writer = PdfWriter()
        writer.append(str(SAMPLES / "BaoCao.pdf"))
        writer.add_blank_page(width=300, height=300)
        writer.write(str(self.pdf))
        report = service.index(self.root)
        self.assertIn("1 trang", report.notices[self.pdf.name])
        self.assertEqual(service.find("phản hồi")[0].path, self.pdf)

    def test_preview(self):
        self.pdf.write_bytes(b"unreadable")
        with patch("smartfile.reader.extract", side_effect=AssertionError):
            service.index(self.root, preview=True)
