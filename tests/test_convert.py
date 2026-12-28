"""The converter without the window:  python tests/test_convert.py   (needs ezdxf and cadcraft-cli; CADCRAFT_CLI says where it is)"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import ezdxf
from ezdxf import bbox

import drawings
from drawings import convert

ENGINE = Path(__file__).parents[1] / "engine" / "convert.py"


class Convert(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(prefix="sraka test Š ")
        self.addCleanup(t.cleanup)
        self.at = Path(t.name)
        self.to = self.at / "DXF č"

    def good(self, src):
        r = convert.result(src, self.to)
        self.assertTrue(r["ok"], r)
        return r

    def bad(self, src, why, to=None):
        r = convert.result(src, to or self.to)
        self.assertFalse(r["ok"], r)
        self.assertEqual(r["why"], why, r)
        return r

    def size(self, name):
        doc = ezdxf.readfile(self.to / name)
        self.assertFalse(doc.audit().has_errors)
        self.assertEqual({e.dxftype() for e in doc.modelspace()} & {"INSERT", "VIEWPORT", "DIMENSION"}, set())
        s = bbox.extents(e for e in doc.modelspace() if e.dxf.layer != "VIEW_NAME").size
        return doc, round(s.x, 1), round(s.y, 1)

    def test_inventor_views(self):
        r = self.good(drawings.inventor(self.at / "1700-10-01 OHIŠJE.dxf"))
        self.assertEqual(r["files"], ["1700-10-01 OHIŠJE.dxf", "1700-10-01 OHIŠJE_1-1.dxf"])
        self.assertEqual(r["made"], ["sheet", "views"])
        self.assertEqual((r["views"], r["short"], r["homeless"], r["lost"], r["unread"]), (2, [], 0, {}, 0))
        doc, *_ = self.size(r["files"][1])
        self.assertEqual(sorted(c.dxf.radius for c in doc.modelspace().query("CIRCLE")), [25, 50])
        self.assertEqual(sorted(t.plain_text() for t in doc.modelspace().query("MTEXT")), ["DISC", "PLATE"])
        doc, *_ = self.size(r["files"][0])   # on the sheet 1:2, each view in its own place only; the sheet begins at 0
        self.assertEqual(sorted((round(c.dxf.center.x), c.dxf.radius) for c in doc.modelspace().query("CIRCLE")), [(125, 12.5), (300, 25)])

    def test_broken_view_is_said(self):
        r = self.good(drawings.inventor(self.at / "long.dxf", says=900))
        self.assertEqual(r["short"], ["PLATE"])
        doc, *_ = self.size("long_1-1.dxf")
        self.assertIn("PLATE - BROKEN VIEW, TOO SHORT", [t.plain_text() for t in doc.modelspace().query("MTEXT")])

    def test_plain_dwg(self):
        src = drawings.dwg(drawings.plain(self.at / "a.dxf"), self.at / "563-12 STARA RISBA.DWG")
        before = src.read_bytes()
        r = self.good(src)
        self.assertEqual((r["files"], r["made"]), (["563-12 STARA RISBA.dxf"], ["model"]))
        self.assertEqual(self.size(r["files"][0])[1:], (300, 100))
        self.assertEqual(src.read_bytes(), before)

    def test_dwg_with_a_sheet(self):
        r = self.good(drawings.dwg(drawings.with_sheet(self.at / "a.dxf"), self.at / "b.dwg"))
        self.assertEqual((r["files"], r["made"], r["lost"]), (["b.dxf", "b_1-1.dxf"], ["sheet", "model"], {}))
        doc, *size = self.size("b.dxf")
        self.assertEqual(size, [287, 200])
        self.assertIn(4, [round(c.dxf.radius, 3) for c in doc.modelspace().query("CIRCLE")])   # the hole, 1:5
        doc, *size = self.size("b_1-1.dxf")
        self.assertEqual(size, [300, 100])
        self.assertEqual(sorted((c.dxf.radius, c.dxf.layer) for c in doc.modelspace().query("CIRCLE")), [(6, "0"), (6, "0"), (7, "OFF"), (20, "0")])
        self.assertTrue(doc.layers.get("OFF").is_off())   # what is hidden in the drawing stays hidden

    def test_without_the_second_file(self):
        for made in (drawings.inventor(self.at / "x.dxf", says=900), drawings.with_sheet(self.at / "y.dxf")):
            r = convert.result(made, self.to, False)
            self.assertEqual((r["ok"], r["files"], r["made"], r["short"]), (True, [made.name], ["sheet"], []))
        self.assertEqual(len(list(self.to.iterdir())), 2)
        self.good(self.at / "x.dxf")
        old = (self.to / "x_1-1.dxf").read_bytes()
        convert.result(self.at / "x.dxf", self.to, False)      # one from before stays
        self.assertEqual((self.to / "x_1-1.dxf").read_bytes(), old)
        r = convert.result(drawings.plain(self.at / "z.dxf"), self.to, False)      # only in the model: that is the first file
        self.assertEqual((r["files"], r["made"]), (["z.dxf"], ["model"]))

    def test_missing_xref_is_said(self):
        doc = ezdxf.readfile(drawings.plain(self.at / "a.dxf"))
        doc.add_xref_def("other.dwg", "OTHER")
        doc.modelspace().add_blockref("OTHER", (0, 0))
        doc.saveas(self.at / "a.dxf")
        self.assertEqual(self.good(self.at / "a.dxf")["lost"], {"XREF": 1})

    def test_names(self):
        (self.at / "one").mkdir(), (self.at / "two").mkdir()
        a, b = drawings.inventor(self.at / "one" / "x.dxf"), drawings.inventor(self.at / "two" / "x.dxf")
        self.assertEqual(self.good(a)["files"], ["x.dxf", "x_1-1.dxf"])
        self.assertEqual(self.good(b)["files"], ["x (2).dxf", "x (2)_1-1.dxf"])
        self.assertEqual(self.good(b)["files"], ["x (2).dxf", "x (2)_1-1.dxf"])   # again: replaced
        self.assertEqual(self.good(a)["files"], ["x.dxf", "x_1-1.dxf"])
        self.assertEqual(len(list(self.to.iterdir())), 4)

    def test_other_files_stay(self):
        self.to.mkdir()
        (self.to / "x.dxf").write_text("mine")
        self.assertEqual(self.good(drawings.plain(self.at / "x.dxf"))["files"], ["x (2).dxf"])
        self.assertEqual((self.to / "x.dxf").read_text(), "mine")

    def test_old_views_go(self):
        self.good(drawings.inventor(self.at / "x.dxf"))
        self.assertEqual(self.good(drawings.plain(self.at / "x.dxf"))["files"], ["x.dxf"])
        self.assertEqual([p.name for p in self.to.iterdir()], ["x.dxf"])

    def test_what_cannot_be_converted(self):
        (self.at / "junk.dwg").write_bytes(b"this is not a drawing")
        (self.at / "empty.dwg").write_bytes(b"")
        self.bad(self.at / "junk.dwg", "open")
        self.bad(self.at / "empty.dwg", "open")
        self.bad(self.at / "none.dwg", "missing")
        self.bad(ENGINE, "not_dwg")
        ezdxf.new().saveas(self.at / "nothing.dxf")
        self.bad(self.at / "nothing.dxf", "empty")
        self.bad(drawings.plain(self.at / "x.dxf"), "folder", self.at / "junk.dwg" / "in a file")
        self.assertFalse(self.to.exists())

    @unittest.skipUnless(sys.platform == "win32", "only Windows holds a file that is open")
    def test_open_in_another_program(self):
        src = drawings.plain(self.at / "x.dxf")
        self.good(src)
        with open(self.to / "x.dxf", "rb"):
            self.bad(src, "locked")
        self.assertEqual([p.name for p in self.to.iterdir()], ["x.dxf"])

    def test_json(self):
        drawings.dwg(drawings.plain(self.at / "a.dxf"), self.at / "č 1.dwg")
        (self.at / "ž 2.dwg").write_bytes(b"no")
        r = subprocess.run([sys.executable, str(ENGINE), "--json", "--to", str(self.to), str(self.at / "č 1.dwg"), str(self.at / "ž 2.dwg")], capture_output=True)
        lines = [json.loads(x) for x in r.stdout.decode("ascii").splitlines()]
        self.assertEqual([x["ok"] for x in lines], [True, False], r.stderr)
        self.assertEqual(lines[0]["files"], ["č 1.dxf"])
        self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
