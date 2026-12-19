from pathlib import Path
from tempfile import TemporaryDirectory
import sys, os
from unittest import TestCase
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"src"))
from smartfile import duplicates as d, service, folders, tags, moves


class Duplicates(TestCase):
    def setUp(self):
        base=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ,LOCALAPPDATA=str(base/"state")))
        self.r=base/"Demo"
        (self.r/"Kho").mkdir(parents=True)
        self.a=self.r/"a.txt"
        self.b=self.r/"b.txt"
        self.a.write_bytes(b"alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi")
        self.b.write_bytes(self.a.read_bytes())
        (self.r/"c.md").write_bytes(self.a.read_bytes()+b" EXTRA")
        service.index(self.r)
        folders.save(self.r,{"Kho":""},{})
        self.rep=d.scan(self.r)
        self.x,self.y=self.rep.groups[0]

    def plans(self):
        return d.plan(self.rep,[self.y.id],"Kho")

    def test_exact(self):
        self.assertEqual(self.rep.extra_bytes,self.a.stat().st_size)
        self.assertEqual(len(self.rep.groups),1)

    def test_near(self):
        self.assertEqual(len(self.rep.pairs),1)
        self.assertFalse(d.scan(self.r,1).pairs)

    def test_only_exact(self):
        with self.assertRaises(ValueError):
            d.plan(self.rep,[service.find("c.md")[0].id],"Kho")

    def test_keep(self):
        with self.assertRaises(ValueError):
            d.plan(self.rep,[self.x.id,self.y.id],"Kho")

    def test_replaced(self):
        self.a.write_bytes(b"x")
        with self.assertRaises(RuntimeError):
            d.execute(self.plans())
        self.assertTrue(self.b.exists())

    def test_changed_copy(self):
        self.b.write_bytes(b"x")
        with self.assertRaises(RuntimeError):
            d.execute(self.plans())

    def test_duplicate_dest(self):
        (self.r/"Kho/b.txt").write_bytes(b"x")
        with self.assertRaises(ValueError):
            self.plans()

    def test_stale(self):
        self.b.unlink()
        r=d.scan(self.r)
        self.assertEqual(len(r.errors),1)
        self.assertFalse(r.groups)

    def test_scope(self):
        service.index(self.r/"Kho")
        with self.assertRaises(ValueError):
            d.scan(self.r)

    def test_csv(self):
        target=self.r/"a.csv"
        d.export(self.rep,target)
        self.assertIn("Gần giống",target.read_text(encoding="utf-8-sig"))
        with self.assertRaises(FileExistsError):
            d.export(self.rep,target)

    def test_batch(self):
        (self.r/"d.txt").write_bytes(self.b.read_bytes())
        service.index(self.r)
        r=d.scan(self.r)
        tags.assign(self.y.id,["FPT"])
        targets=d.execute(d.plan(r,[f.id for f in r.groups[0][1:]],"Kho"))
        self.assertEqual(len(targets),2)
        self.assertEqual(tags.show(self.y.id),(self.r/"Kho/b.txt",["FPT"]))
        for _ in targets:
            moves.apply(moves.reverse(self.r,moves.history(self.r)))
        self.assertEqual(tags.show(self.y.id),(self.b,["FPT"]))
        self.assertTrue((self.r/"d.txt").exists())

    def test_empty(self):
        for f in (self.a,self.b):
            f.write_bytes(b"")
        service.index(self.r)
        self.assertFalse(d.scan(self.r).groups)

    def test_equal_size(self):
        self.b.write_bytes(b"X"*self.a.stat().st_size)
        service.index(self.r)
        self.assertFalse(d.scan(self.r).groups)
