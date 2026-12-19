"""Đề xuất trên thư viện tạm. Test không cần tải mô hình."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from smartfile import folders, service, organization as org


class OrganizationTests(TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(base / "state")))
        self.root = base / "Demo"
        self.root.mkdir()
        self.doc = self.root / "file.TXT"
        self.doc.write_text("Báo cáo tuần 5. Nhóm ghi nhận phản hồi sau buổi trình diễn.", encoding="utf8")
        service.index(self.root)
        self.hit = service.find("file.TXT")[0]
        self.items = {}
        for path, desc in [("Đi làm/Báo cáo tuần","Báo cáo tiến độ"), ("Học/Python","Lập trình Python"),
                           ("Biên bản họp","Ghi chú cuộc họp"), ("Ảnh","Ảnh gia đình")]:
            self.items = folders.add(self.items, path, desc)
        folders.save(self.root, self.items, {})
        folders.apply(folders.preview(self.root, self.items))

    def run_rules(self):
        return org.suggest(self.hit, self.root, True)

    def test_period_and_extension(self):
        self.assertEqual(self.run_rules().filename, "Bao_cao_tuan_05.TXT")

    def test_meeting(self):
        self.doc.write_text("Biên bản họp nhóm. Tổng hợp phản hồi.", encoding="utf8")
        service.index(self.root)
        result = self.run_rules()
        self.assertEqual(result.filename, "Bien_ban_hop_nhom.TXT")
        self.assertEqual(result.choices[0].path, "Biên bản họp")

    def test_isolated_syllable(self):
        self.assertNotIn("Học/Python", [c.path for c in self.run_rules().choices])

    def test_collisions(self):
        path = self.root / "Đi làm/Báo cáo tuần/Bao_cao_tuan_05.TXT"
        path.write_bytes(b"keep")
        self.assertIn("Trùng", self.run_rules().choices[0].warning)
        self.assertEqual(path.read_bytes(), b"keep")

    def test_readonly(self):
        before = [(p, p.stat().st_mtime_ns) for p in self.root.rglob("*")]
        with patch.object(org, "similarities", side_effect=AssertionError):
            self.run_rules()
        self.assertEqual(before, [(p, p.stat().st_mtime_ns) for p in self.root.rglob("*")])

    def test_changed_body(self):
        self.doc.write_text("Khác", encoding="utf8")
        with self.assertRaises(ValueError):
            self.run_rules()

    def test_no_selection(self):
        with self.assertRaises(ValueError):
            org.suggest(None, self.root)

    def test_missing_folder(self):
        (self.root / "Đi làm/Báo cáo tuần").rmdir()
        result = self.run_rules()
        self.assertEqual(result.skipped, 1)
        self.assertFalse((self.root / "Đi làm/Báo cáo tuần").exists())

    def test_no_destinations(self):
        folders.save(self.root, {}, self.items)
        with self.assertRaises(ValueError):
            self.run_rules()

    def test_wrong_root(self):
        with self.assertRaises(ValueError):
            org.suggest(self.hit, self.root.parent, True)

    def test_empty_topic(self):
        self.doc.write_text("xyz789", encoding="utf8")
        service.index(self.root)
        result = self.run_rules()
        self.assertEqual(result.filename, "file.TXT")
        self.assertFalse(result.choices)

    def test_combined_limit(self):
        info = org.classification.analyze(self.hit.id, rules_only=True)
        with patch.object(org.classification, "analyze", return_value=info), \
             patch.object(org, "similarities", return_value=[.81]*4):
            result = org.suggest(self.hit, self.root)
        self.assertEqual(len(result.choices), 3)
        self.assertEqual(result.choices[0].path, "Đi làm/Báo cáo tuần")

    def test_concurrent_edit(self):
        info = org.classification.analyze(self.hit.id, rules_only=True)
        def update(*args):
            folders.save(self.root, {}, self.items)
            return [.81]*4
        with patch.object(org.classification, "analyze", return_value=info), \
             patch.object(org, "similarities", side_effect=update), self.assertRaises(ValueError):
            org.suggest(self.hit, self.root)

    def test_untrusted_name(self):
        info = org.classification.analyze(self.hit.id, rules_only=True)
        from dataclasses import replace
        unsafe = replace(info, category_evidence="CON", keywords=())
        self.assertEqual(org.filename(unsafe)[0], "Tai_lieu_Con.TXT")
