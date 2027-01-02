"""The finished program, used like a person would use it:  python tests/test_window.py <folder with SRAKA.exe>

Only on Windows with a desktop. Needs ezdxf, uiautomation and pillow. The pictures go into the folder `shots`.
"""
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROGRAM = Path(sys.argv.pop(1)).resolve()
os.environ["CADCRAFT_CLI"] = str(PROGRAM / "program" / "cadcraft" / "cadcraft-cli.exe")
import ezdxf
import uiautomation as ui
from PIL import ImageGrab

import drawings

SHOTS = HERE.parent / "shots"
SHOTS.mkdir(exist_ok=True)
MEMORY = Path(os.environ["LOCALAPPDATA"], "SRAKA", "destination.txt")
ui.SetGlobalSearchTimeout(5)


class Window(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t = tempfile.TemporaryDirectory(prefix="sraka test Š ", ignore_cleanup_errors=True)
        cls.addClassCleanup(t.cleanup)
        cls.src = Path(t.name, "N26-0700", "RISBE")
        cls.src.mkdir(parents=True)
        (cls.src / "PODMAPA").mkdir()
        made = drawings.dwg(drawings.plain(Path(t.name, "a.dxf")), Path(t.name, "a.dwg"))
        for n in ("1700-10-01 OHIŠJE.dwg", "1700-20-01 TRANSPORTER.dwg", "1700-30-02 GRED.dwg", "PODMAPA/1700-31-01 POKROV.DWG"):
            shutil.copyfile(made, cls.src / n)
        (cls.src / "1700-40-05 POKVARJENA.dwg").write_bytes(b"this is not a drawing")
        (cls.src / "opis.txt").write_text("no drawing")

    def setUp(self):
        MEMORY.unlink(missing_ok=True), MEMORY.with_name("1-1.txt").unlink(missing_ok=True)
        t = tempfile.TemporaryDirectory(prefix="sraka to ", ignore_cleanup_errors=True)
        self.addCleanup(t.cleanup)
        self.to = Path(t.name, "DXF č")

    def start(self, *args, program=PROGRAM):
        p = subprocess.Popen([str(program / "SRAKA.exe"), *map(str, args)])
        self.addCleanup(lambda: (p.kill(), p.wait()))
        self.p, self.w = p, ui.WindowControl(searchDepth=1, Name="SRAKA", ProcessId=p.pid)
        self.assertTrue(self.w.Exists(20), "no window")
        self.w.SetActive()
        time.sleep(1)

    def shot(self, name):
        time.sleep(0.3)
        r = self.w.BoundingRectangle
        ImageGrab.grab((r.left, r.top, r.right, r.bottom), all_screens=True).save(SHOTS / f"{name}.png")

    def by(self, name):
        return self.w.Control(AutomationId=name)

    def click(self, name):
        self.by(name).GetPattern(ui.PatternId.InvokePattern).Invoke()

    def status(self):
        return self.by("status").Name

    def wait(self, good, seconds=90):
        end = time.time() + seconds
        while time.time() < end:
            if good(self.status()):
                return self.status()
            time.sleep(0.05)
        self.shot("timeout")
        self.fail("still: " + self.status())

    def rows(self):
        return [x.Name for x in self.by("list").GetChildren() if x.ControlTypeName == "ListItemControl"]

    def set_target(self, path):
        self.by("target").GetPattern(ui.PatternId.ValuePattern).SetValue(str(path))

    def seen(self, name):
        c = self.by(name)
        return c.Exists(0.3) and not c.IsOffscreen

    def test_1_empty(self):
        self.start()
        self.shot("1-empty")
        self.assertEqual(self.status(), "No drawings on the list yet")
        self.assertFalse(self.by("go").IsEnabled)
        self.assertTrue(self.by("target").GetPattern(ui.PatternId.ValuePattern).Value.endswith("\\SRAKA"))

    def test_2_convert(self):
        self.start(self.src)
        self.wait(lambda s: s == "5 drawings on the list")
        self.assertEqual([r.split(",")[0] for r in self.rows()], ["1700-10-01 OHIŠJE.dwg", "1700-20-01 TRANSPORTER.dwg", "1700-30-02 GRED.dwg", "1700-40-05 POKVARJENA.dwg", "1700-31-01 POKROV.DWG"])
        self.shot("2-list")
        self.set_target(self.to)
        t = time.time()
        self.click("go")
        self.wait(lambda s: s.startswith("Converting 2"))
        self.shot("3-converting")
        self.wait(lambda s: s.startswith("Converted"))
        print(f"five drawings: {time.time() - t:.1f} s")
        self.shot("4-done")
        self.assertEqual(self.status(), "Converted: 4  ·  failed: 1")
        self.assertIn("1700-40-05 POKVARJENA.dwg, Failed, CADCraft cannot open it", self.rows())
        self.assertIn("1700-10-01 OHIŠJE.dwg, Converted, 1 file: model 1:1", self.rows())
        self.assertEqual(sorted(p.name for p in self.to.iterdir()), ["1700-10-01 OHIŠJE.dxf", "1700-20-01 TRANSPORTER.dxf", "1700-30-02 GRED.dxf", "1700-31-01 POKROV.dxf"])
        self.assertEqual(len(ezdxf.readfile(self.to / "1700-10-01 OHIŠJE.dxf").modelspace().query("CIRCLE")), 1)
        self.assertTrue(self.seen("open") and not self.seen("go"))
        self.assertEqual(MEMORY.read_text("utf-8"), str(self.to))
        self.assertEqual(list(Path(tempfile.gettempdir()).glob("sraka-*")), [])

    def test_3_stop(self):
        many = self.to.parent / "many"      # so many that it is surely stopped in the middle
        many.mkdir()
        for i in range(1, 41):
            shutil.copyfile(self.src / "1700-10-01 OHIŠJE.dwg", many / f"1700-50-{i:02}.dwg")
        self.start(many)
        self.wait(lambda s: s == "40 drawings on the list")
        self.set_target(self.to)
        self.click("go")
        self.wait(lambda s: s.startswith("Converting"))
        time.sleep(0.4)
        self.click("stop")
        self.wait(lambda s: s.startswith("40 drawings on the list"), 10)
        self.assertEqual([r for r in self.rows() if "Converting" in r], [])
        self.assertNotIn("cadcraft-cli", subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace").stdout)
        self.assertEqual([p.name for p in self.to.glob("*.part")], [])
        made = len(list(self.to.iterdir()))
        self.click("go")      # it goes on from there
        self.wait(lambda s: s.startswith("Converting"))
        self.p.kill(), self.p.wait()
        time.sleep(1)         # what it was running ends with it
        self.assertNotIn("cadcraft-cli", subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace").stdout)
        self.assertLess(made, 40)

    def test_4_wrong_folder(self):
        self.start(self.src / "1700-10-01 OHIŠJE.dwg")
        self.wait(lambda s: s == "1 drawing on the list")
        self.set_target("nekam")
        self.click("go")
        self.wait(lambda s: s.startswith("Enter the full path"), 5)
        self.shot("5-wrong-folder")

    def test_4b_real_size(self):
        sheet = drawings.dwg(drawings.with_sheet(self.to.parent / "b.dxf"), self.to.parent / "b.dwg")
        chosen = lambda: [n for n in ("separate", "same", "none") if self.by(n).GetPattern(ui.PatternId.SelectionItemPattern).IsSelected]
        before = "separate"
        for how, files, more in (("separate", ["b.dxf", "b_1-1.dxf"], "2 files: sheet and model 1:1"), ("same", ["b.dxf"], "1 file: sheet and model 1:1"), ("none", ["b.dxf"], "1 file: sheet")):
            self.start(sheet)
            self.assertEqual(chosen(), [before])      # it is remembered
            self.by(how).GetPattern(ui.PatternId.SelectionItemPattern).Select()
            self.assertEqual(chosen(), [how])
            self.set_target(self.to / how)
            self.click("go")
            self.wait(lambda s: s.startswith("Converted"))
            self.assertEqual(sorted(p.name for p in (self.to / how).iterdir()), files)
            self.assertEqual(self.rows(), ["b.dwg, Converted, " + more])
            self.shot("9-" + how)
            self.p.kill(), self.p.wait()
            before = how

    def test_5_drag(self):
        self.start()
        self.w.GetPattern(ui.PatternId.TransformPattern).Move(300, 60)
        names = Path(tempfile.gettempdir(), "drag these.txt")
        names.write_text("\n".join(map(str, (self.src / "PODMAPA", self.src / "1700-10-01 OHIŠJE.dwg", self.src / "opis.txt"))), "utf-8-sig")
        self.addCleanup(names.unlink)
        d = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(HERE / "drag.ps1"), str(names)])
        self.addCleanup(d.kill)
        self.assertTrue(ui.WindowControl(searchDepth=1, Name="DRAG FROM HERE").Exists(30))
        time.sleep(1)
        move, button = ctypes.windll.user32.SetCursorPos, ctypes.windll.user32.mouse_event
        r = self.by("target").BoundingRectangle      # over the box for the folder, which itself takes no files, and then onto the list
        move(100, 100), time.sleep(0.3), button(2, 0, 0, 0, 0), time.sleep(0.3)
        for i in range(21):
            move(100 + (r.xcenter() - 100) * i // 20, 100 + (r.ycenter() - 100) * i // 20), button(1, 0, 0, 0, 0), time.sleep(0.03)
        self.shot("6-dragging")
        button(4, 0, 0, 0, 0)
        self.wait(lambda s: s == "Only DWG drawings go on the list. Left out: 1", 10)
        self.assertEqual(sorted(x.split(",")[0] for x in self.rows()), ["1700-10-01 OHIŠJE.dwg", "1700-31-01 POKROV.DWG"])
        self.click("clear")
        self.wait(lambda s: s == "No drawings on the list yet", 5)

    def test_6_maximized(self):
        self.start(self.src)
        self.by("maximize").Click(simulateMove=False)
        time.sleep(1)
        self.shot("7-maximized")
        self.assertEqual(self.by("maximize").Name, "Restore")

    def test_7_choose_folder(self):
        self.to.mkdir()
        self.start(self.src / "1700-10-01 OHIŠJE.dwg")
        self.set_target(self.to)
        for button, title in (("choose", "Where should the DXF files go?"), ("addFolder", "Add all drawings from a folder")):
            self.click(button)
            d = self.w.WindowControl(searchDepth=3, Name=title)
            self.assertTrue(d.Exists(10), title)
            self.shot("8-" + button)
            if button == "choose":      # it opens in the folder that is in the box; without another choice that one is taken
                d.ButtonControl(Name="Select folder").GetPattern(ui.PatternId.InvokePattern).Invoke()
            else:
                d.SendKeys("{Esc}")
            self.assertTrue(ui.WaitForDisappear(d, 10))
            self.assertEqual(os.path.realpath(self.by("target").GetPattern(ui.PatternId.ValuePattern).Value), os.path.realpath(self.to))
            self.assertEqual(self.status(), "1 drawing on the list")

    def test_8_not_unpacked(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            shutil.copyfile(PROGRAM / "SRAKA.exe", Path(t, "SRAKA.exe"))
            self.start(self.src / "1700-10-01 OHIŠJE.dwg", program=Path(t))
            self.click("go")
            self.wait(lambda s: "Unpack the whole ZIP" in s, 5)
            self.p.kill(), self.p.wait()


if __name__ == "__main__":
    unittest.main(verbosity=2)
