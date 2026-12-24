"""Hồi quy QA vòng 1 bằng dữ liệu tạm, không cần trọng số mô hình."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Obj
from unittest import TestCase
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from smartfile import folders, moves, service, tags, vector_store, watcher
from smartfile.gui import assistant, library, management, workspace
from smartfile.llm import classification, summary
from smartfile.rag import answer, evaluation


class RoundOne(TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(self.tmp / "state")))
        self.root = self.tmp / "A"
        self.root.mkdir()
        self.src = self.root / "abc.txt"
        self.src.write_bytes(b"original")
        service.index(self.root)
        self.hit = service.find("abc.txt")[0]

    def test_old_watcher_cannot_activate(self):
        other = self.tmp / "B"
        other.mkdir()
        (other / "b.txt").write_bytes(b"keep")
        service.index(other)
        for names in (None, {"abc.txt"}, {"."}):
            with self.assertRaises(RuntimeError):
                watcher.sync(self.root, names)
            self.assertEqual(library.active(), other)
            self.assertEqual(len(service.find("keep")), 1)

    def test_case_preserves_id_labels_history_and_vector(self):
        tags.assign(self.hit.id, ["Nhãn"])
        workspace.mark(self.root, self.hit)
        workspace.mark(self.root, self.hit, opened=True)
        encoder = Obj(tokenizer=lambda text, **kw: {"input_ids": [1, 2, 3]},
                      encode_passages=lambda texts: Obj(tolist=lambda: [[1.] + [0.] * 383 for t in texts]))
        with patch.object(vector_store, "_load", return_value=encoder):
            vector_store.build()
        self.src.rename(self.root / "AbC.txt")
        service.index(self.root)
        hit = service.find("abc.txt")[0]
        self.assertEqual((hit.id, hit.path.name), (self.hit.id, "AbC.txt"))
        self.assertEqual(tags.show(hit.id)[1], ["Nhãn"])
        self.assertTrue(all(hit.id in part for part in workspace.lists(self.root)))
        self.assertEqual(vector_store.status()[-2:], (0, 1))

    def test_case_directory(self):
        sub = self.root / "notes"
        sub.mkdir()
        self.src.rename(sub / self.src.name)
        service.index(self.root)
        fid = service.find("abc.txt")[0].id
        sub.rename(self.root / "Notes")
        watcher.sync(self.root, None)
        self.assertEqual(service.find("abc.txt")[0].id, fid)

    def test_case_different_object(self):
        self.src.rename(self.tmp / "old")
        (self.root / "ABC.txt").write_bytes(b"another")
        service.index(self.root)
        self.assertNotEqual(service.find("abc.txt")[0].id, self.hit.id)

    def test_case_move_at_root_and_undo(self):
        tags.assign(self.hit.id, ["A"])
        plan = moves.prepare(self.root, self.hit, ".", "Abc.txt")
        moves.apply(plan)
        self.assertIn("Abc.txt", os.listdir(self.root))
        moves.apply(moves.reverse(self.root, moves.history(self.root)))
        self.assertIn("abc.txt", os.listdir(self.root))
        self.assertEqual(tags.show(self.hit.id)[1], ["A"])

    def test_independent_undo_after_modified_move(self):
        (self.root / "b.txt").write_bytes(b"two")
        service.index(self.root)
        for name in ("abc.txt", "b.txt"):
            hit = service.find(name)[0]
            moves.apply(moves.prepare(self.root, hit, ".", "new-" + name))
        edited = self.root / "new-b.txt"
        edited.write_bytes(b"edited")
        service.index(self.root)
        rows = moves.history(self.root)
        with self.assertRaises(ValueError):
            moves.apply(moves.reverse(self.root, rows))
        moves.apply(moves.reverse(self.root, rows, rows[1]["id"]))
        self.assertEqual(edited.read_bytes(), b"edited")
        self.assertEqual(self.src.read_bytes(), b"original")
        self.assertFalse(moves.history(self.root)[0]["undone"])

    def test_dependent_undo_rejected(self):
        moves.apply(moves.prepare(self.root, self.hit, ".", "second.txt"))
        old = moves.reverse(self.root, moves.history(self.root))
        moves.apply(moves.prepare(self.root, service.find("second.txt")[0], ".", "third.txt"))
        self.assertIsNone(moves.reverse(self.root, moves.history(self.root), old.undo_id))
        with self.assertRaises(ValueError):
            moves.apply(old)

    def test_file_removed_during_read(self):
        def disappear(*args):
            self.src.unlink()
            raise FileNotFoundError()
        with patch.object(service, "read_content", side_effect=disappear):
            report = service.index(self.root)
        self.assertFalse(service.find("abc.txt"))
        self.assertFalse(report.files)

    def test_pick_id_beyond_limit(self):
        for i in range(205):
            (self.root / f"{i:03}-abc.txt").touch()
        service.index(self.root)
        args = ("abc.txt", "Tất cả tệp", "Liên quan", "Từ khóa", {})
        self.assertTrue(management.search(*args).more)
        self.assertEqual(management.search(*args, pick_id=self.hit.id).hits[0].id, self.hit.id)
        with self.assertRaises(ValueError):
            management.search(*args, pick_id=-1)

    def test_folder_case(self):
        items = folders.add({}, "Có sẵn/Nhánh")
        self.assertEqual(folders.remove(items, "có sẵn"), {})

    def test_numbered_summary(self):
        self.assertEqual(summary._pieces("1. Báo cáo. 2. Giá 3.5."), ["1. Báo cáo.", "2. Giá 3.5."])
        self.assertEqual(summary._pieces("1.1. Đề mục."), ["1.1. Đề mục."])

    def test_negation(self):
        for text in ("Đây không phải hợp đồng.", "Đây không phải là một bản hợp đồng."):
            self.assertNotEqual(classification._category(text, ["hợp đồng"])[0], "Hợp đồng")
            self.assertFalse(classification._keywords("hợp đồng", text))
        self.assertEqual(classification._category("Hợp đồng thuê.", [])[0], "Hợp đồng")

    def test_quantities(self):
        q = "Trong tuần 3 nhóm có bao nhiêu buổi họp?"
        for value in ("3", "4", "ba"):
            self.assertTrue(answer._relevant(q, f"Trong tuần 3 nhóm có {value} buổi họp."))
        for text in ("Tuần 3 nhóm có buổi họp.", "Tuần 3 nhóm có buổi họp lúc 9 giờ.",
                     "Tuần 4 nhóm có 5 buổi họp."):
            self.assertFalse(answer._relevant(q, text))

    def test_table_trailing_prose(self):
        hit = Obj(excerpt="Nhiệm vụ\nNgười phụ trách\nGhi biên bản\nLan\nCuộc họp kết thúc.")
        self.assertEqual(answer._assignments("Ai phụ trách ghi biên bản?", [hit]),
                         [(1, "Ghi biên bản", "Lan")])

    def test_direct_quote_ambiguous(self):
        q = "Nhóm gửi báo cáo khi nào?"
        sources = [Obj(excerpt="Nhóm gửi báo cáo vào tháng 3."),
                   Obj(excerpt="Nhóm gửi báo cáo vào tháng 5.")]
        self.assertFalse(answer._select(q, sources, Obj(text="?", capped=False))[-1])
        self.assertFalse(answer._select(q, [Obj(excerpt="Nhóm gửi báo cáo cho Lan.")],
                                        Obj(text="?", capped=False))[-1])

    def test_fixtures_with_invalid_draft(self):
        service.index(ROOT / "tests" / "fixtures" / "sprint4")
        hits = [service.find(name)[0] for name in (evaluation.DOC, evaluation.PDF)]
        sources = [Obj(path=h.path, excerpt=summary.source(h.id).body) for h in hits]
        for case in evaluation.CASES:
            with self.subTest(case=case.question):
                rows = answer._assignments(case.question, sources)
                if rows:
                    reply = answer.Reply(*answer._from_table(rows), answered=True)
                else:
                    mode, text, refs, ok = answer._select(case.question, sources, Obj(text="?", capped=False))
                    reply = answer.Reply(mode, text, refs, answered=ok)
                self.assertEqual(reply.answered, bool(case.file))
                if case.file:
                    self.assertIn(case.expected, reply.text)
                    self.assertEqual(sources[reply.refs[0]-1].path.name, case.file)

    def test_same_session_model(self):
        cache = {}
        with patch.object(assistant.local, "LocalLLM") as load:
            load.return_value.ask.return_value = Obj(text="ok", capped=False, history_used=0, output_tokens=1)
            for device in ("cpu", "cpu", "cuda"):
                assistant.chat("Chào", device=device, cache=cache)
            self.assertEqual(load.call_count, 2)
            self.assertEqual(list(cache), ["cuda"])

    def test_metadata_visible(self):
        (self.root / "bad.pdf").write_bytes(b"bad")
        service.index(self.root)
        self.assertTrue(service.find("bad.pdf")[0].metadata_only)
        self.assertFalse(service.find("abc.txt")[0].metadata_only)

    def test_first_session_concurrency(self):
        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(workspace.lists, [self.root] * 8))
        self.assertTrue(all(r == rows[0] for r in rows))

    def test_help_has_no_side_effects(self):
        for script in ("duplicate_demo.py", "file_watcher.py"):
            path = ROOT / "scripts" / script
            if not path.exists():
                continue
            demo = self.tmp / script
            demo.mkdir()
            target = demo / "scripts" / script
            target.parent.mkdir()
            target.write_bytes(path.read_bytes())
            env = dict(os.environ, TMP=str(demo), TEMP=str(demo), TMPDIR=str(demo),
                       PYTHONIOENCODING="cp1252:strict", PYTHONUTF8="0")
            cmd = subprocess.run([sys.executable, "-B", str(target), "--help"], cwd=demo,
                                 env=env, capture_output=True, timeout=8)
            self.assertEqual(cmd.returncode, 0, cmd.stderr)
            help_text = cmd.stdout.decode("utf-8")
            self.assertIn("--help", help_text)
            self.assertIn("Tạo thư viện" if script == "duplicate_demo.py" else "Ghi nhật ký", help_text)
            self.assertEqual(list(demo.iterdir()), [target.parent])

    def test_rounded_percentages(self):
        from smartfile.gui.desktop import percentages
        self.assertEqual(percentages([1, 1, 1]), [34, 33, 33])
        self.assertEqual(percentages([]), [])

    def test_too_large_reported_before_read(self):
        from smartfile import reader
        from smartfile.documents import MetadataOnly
        item = Obj(relative="abc.txt", size=65*1024**2)
        with self.assertRaisesRegex(MetadataOnly, "64 MiB"):
            reader.read_content(self.root, item)

    def test_partial_case_rename(self):
        self.src.rename(self.root / "ABC.txt")
        watcher.sync(self.root, {"abc.txt", "ABC.txt"})
        self.assertEqual(service.find("abc.txt")[0].id, self.hit.id)

    def test_dialog_modules_import(self):
        from smartfile.gui import app, panel, duplicates, structure
        self.assertTrue(all((app.App, panel.Panel, duplicates.Review, structure.Editor)))
