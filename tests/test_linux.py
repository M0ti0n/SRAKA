"""The installed program (/opt/sraka), on a real or a virtual screen (Xvfb with a window manager):

    /opt/sraka/python/bin/python3.13 -B tests/test_linux.py

Needs xdotool. The pictures go into the folder `shots`.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HOME = tempfile.TemporaryDirectory(prefix="sraka home ")
os.environ["XDG_CONFIG_HOME"] = HOME.name
sys.path.insert(0, "/opt/sraka")
os.environ["CADCRAFT_CLI"] = "/opt/sraka/cadcraft/cadcraft-cli"
import ezdxf
from PySide6.QtCore import QEvent, Qt, QUrl
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QApplication

import drawings
import window

SHOTS = Path(__file__).resolve().parent.parent / "shots"
SHOTS.mkdir(exist_ok=True)


def rest(ms):
    end = time.time() + ms / 1000
    while time.time() < end:
        QApplication.processEvents()
        time.sleep(0.003)


def press(widget, at):
    """The left mouse button. (Qt's own QTest is not in the package.)"""
    for kind, held in ((QEvent.MouseButtonPress, Qt.LeftButton), (QEvent.MouseButtonRelease, Qt.NoButton)):
        QApplication.sendEvent(widget, QMouseEvent(kind, at.toPointF(), widget.mapToGlobal(at).toPointF(), Qt.LeftButton, held, Qt.NoModifier))


def of_sraka():
    """Processes of the converter that still run."""
    for _ in range(40):      # one that was just ended may still be writing for a moment
        r = subprocess.run(["ps", "-eo", "stat=,args="], capture_output=True, text=True).stdout.splitlines()
        left = [x for x in r if ("convert.py --json" in x or "cadcraft-cli" in x) and not x.startswith("Z")]
        if not left:
            break
        time.sleep(0.05)
    return left


class Window(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t = tempfile.TemporaryDirectory(prefix="sraka test Š ")
        cls.addClassCleanup(t.cleanup)
        cls.src = Path(t.name, "N26-0700", "RISBE")
        (cls.src / "SUBFOLDER").mkdir(parents=True)
        plain = drawings.dwg(drawings.plain(Path(t.name, "a.dxf")), Path(t.name, "a.dwg"))
        sheet = drawings.dwg(drawings.with_sheet(Path(t.name, "b.dxf")), Path(t.name, "b.dwg"))
        for n, d in (("1700-10-01 OHIŠJE.dwg", sheet), ("1700-20-01 TRANSPORTER.dwg", plain), ("1700-100-02 GRED.dwg", plain), ("SUBFOLDER/1700-31-01 POKROV.DWG", plain)):
            shutil.copyfile(d, cls.src / n)
        (cls.src / "1700-40-05 BROKEN.dwg").write_bytes(b"this is not a drawing")
        (cls.src / "notes.txt").write_text("no drawing")

    def setUp(self):
        window.MEMORY.unlink(missing_ok=True), window.REAL_SIZE.unlink(missing_ok=True)
        t = tempfile.TemporaryDirectory(prefix="sraka-to ")
        self.addCleanup(t.cleanup)
        self.to = Path(t.name, "DXF č")
        self.w = window.Window()
        self.addCleanup(self.w.close)
        self.w.show()
        rest(300)

    def shot(self, name):
        rest(150)
        self.w.grab().save(str(SHOTS / f"linux-{name}.png"))

    def click(self, b):
        self.assertTrue(b.isVisible() and b.isEnabled(), b.text())
        press(b, b.rect().center())

    def wait(self, good, seconds=60):
        end = time.time() + seconds
        while time.time() < end:
            if good(self.w.status.text()):
                return
            rest(10)
        self.shot("timeout")
        self.fail("still: " + self.w.status.text())

    def names(self):
        return [d.name for d in self.w.model.all]

    def test_1_empty(self):
        self.shot("1-empty")
        self.assertEqual(self.w.status.text(), "No drawings on the list yet")
        self.assertFalse(self.w.go.isEnabled())
        self.assertTrue(self.w.target.text().endswith("/SRAKA"))

    def test_2_convert(self):
        self.w.add([str(self.src)])
        self.wait(lambda s: s == "5 drawings on the list")
        self.assertEqual(self.names(), ["1700-10-01 OHIŠJE.dwg", "1700-20-01 TRANSPORTER.dwg", "1700-40-05 BROKEN.dwg", "1700-100-02 GRED.dwg", "1700-31-01 POKROV.DWG"])
        self.shot("2-list")
        self.w.target.setText(str(self.to))
        t = time.time()
        self.click(self.w.go)
        self.wait(lambda s: s == "Converting 2 of 5")
        self.shot("3-converting")
        self.wait(lambda s: s.startswith("Converted"))
        print(f"five drawings: {time.time() - t:.1f} s")
        self.shot("4-done")
        self.assertEqual(self.w.status.text(), "Converted: 4  ·  failed: 1")
        said = {d.name: d.more for d in self.w.model.all}
        self.assertEqual(said["1700-10-01 OHIŠJE.dwg"], "2 files: sheet and model 1:1")
        self.assertEqual(said["1700-20-01 TRANSPORTER.dwg"], "1 file: model 1:1")
        self.assertEqual(said["1700-40-05 BROKEN.dwg"], "CADCraft cannot open it")
        self.assertEqual(sorted(p.name for p in self.to.iterdir()), ["1700-10-01 OHIŠJE.dxf", "1700-10-01 OHIŠJE_1-1.dxf", "1700-100-02 GRED.dxf", "1700-20-01 TRANSPORTER.dxf", "1700-31-01 POKROV.dxf"])
        self.assertEqual(len(ezdxf.readfile(self.to / "1700-20-01 TRANSPORTER.dxf").modelspace().query("CIRCLE")), 1)
        self.assertTrue(self.w.open.isVisible() and not self.w.go.isVisible())
        self.assertEqual(window.MEMORY.read_text("utf-8"), str(self.to))

    def test_3_stop(self):
        many = self.to.parent / "many"
        many.mkdir()
        for i in range(1, 41):
            shutil.copyfile(self.src / "1700-20-01 TRANSPORTER.dwg", many / f"1700-50-{i:02}.dwg")
        self.w.add([str(many)])
        self.wait(lambda s: s == "40 drawings on the list")
        self.w.target.setText(str(self.to))
        for _ in range(2):   # it can be stopped and goes on
            self.click(self.w.go)
            rest(700)
            self.click(self.w.stop)
            self.wait(lambda s: s.startswith("40 drawings on the list"), 5)
            self.assertEqual(of_sraka(), [])
            self.assertEqual(self.w.model.count(window.WORKING), 0)
        self.click(self.w.go)
        rest(300)
        self.w.close()       # closed in the middle
        self.assertEqual(of_sraka(), [])
        self.assertEqual(list(Path(tempfile.gettempdir()).glob("sraka-????????")), [])
        self.assertEqual(list(self.to.glob("*.part")), [])

    def test_4_wrong_folder(self):
        self.w.add([str(self.src / "1700-10-01 OHIŠJE.dwg")])
        self.wait(lambda s: s == "1 drawing on the list")
        self.w.target.setText("somewhere")
        self.click(self.w.go)
        self.assertTrue(self.w.status.text().startswith("Enter the full path"))
        self.shot("5-wrong-folder")

    def test_4b_real_size(self):
        self.assertEqual(self.w.chosen(), "separate")
        self.w.add([str(self.src / "1700-10-01 OHIŠJE.dwg")])
        self.wait(lambda s: s == "1 drawing on the list")
        for how, more in (("same", "1 file: sheet and model 1:1"), ("none", "1 file: sheet")):
            press(self.w.real_size[how], self.w.real_size[how].rect().center())
            again = window.Window()      # it is remembered
            self.assertEqual(again.chosen(), how)
            again.close()
            self.w.target.setText(str(self.to / how))
            self.click(self.w.go)
            self.wait(lambda s: s.startswith("Converted"))
            self.assertEqual([p.name for p in (self.to / how).iterdir()], ["1700-10-01 OHIŠJE.dxf"])
            self.assertEqual(self.w.model.all[0].more, more)
            self.shot("7-" + how)
            self.w.add([str(self.src / "1700-10-01 OHIŠJE.dwg")])
            self.wait(lambda s: s == "1 drawing on the list")
        window.REAL_SIZE.unlink(), window.REAL_SIZE.with_name("no-1-1").touch()      # what 0.2.2 left
        self.addCleanup(window.REAL_SIZE.with_name("no-1-1").unlink)
        self.assertEqual(window.remembered_real_size(), "none")

    def test_5_drag(self):
        self.w.move(250, 60)
        d = subprocess.Popen([sys.executable, "-B", str(Path(__file__).with_name("drag.py")), str(self.src / "SUBFOLDER"), str(self.src / "1700-10-01 OHIŠJE.dwg"), str(self.src / "notes.txt")])
        self.addCleanup(lambda: (d.kill(), d.wait()))
        rest(2500)
        do = lambda *a: (subprocess.run(["xdotool", *map(str, a)], check=True), rest(40))
        g = self.w.target.mapToGlobal(self.w.target.rect().center())     # over the box for the folder, which itself takes no files
        do("mousemove", 60, 60), do("mousedown", 1)
        for i in range(1, 21):
            do("mousemove", 60 + (g.x() - 60) * i // 20, 60 + (g.y() - 60) * i // 20)
        rest(300)
        self.assertTrue(self.w.over)
        self.shot("6-dragging")
        do("mouseup", 1)
        self.wait(lambda s: s == "Only DWG drawings go on the list. Left out: 1", 10)
        self.assertEqual(sorted(self.names()), ["1700-10-01 OHIŠJE.dwg", "1700-31-01 POKROV.DWG"])

    def test_6_remove_and_clear(self):
        self.w.add([str(self.src)])
        self.wait(lambda s: s == "5 drawings on the list")
        v = self.w.list
        press(v.viewport(), v.visualRect(self.w.model.index(0, 3)).center())
        self.assertEqual(self.names()[0], "1700-20-01 TRANSPORTER.dwg")
        press(v.viewport(), v.visualRect(self.w.model.index(1, 0)).center())
        QApplication.sendEvent(v, QKeyEvent(QEvent.KeyPress, Qt.Key_Delete, Qt.NoModifier))
        self.assertEqual(self.w.status.text(), "3 drawings on the list")
        self.click(self.w.clear)
        self.assertEqual(self.w.status.text(), "No drawings on the list yet")

    def test_7_folder_of_a_windows_server(self):
        with tempfile.TemporaryDirectory() as run:      # as GNOME keeps smb://server/share
            m = Path(run, "gvfs", "smb-share:server=server,share=orders", "N26-0700")
            m.mkdir(parents=True)
            old, os.environ["XDG_RUNTIME_DIR"] = os.environ.get("XDG_RUNTIME_DIR"), run
            try:
                self.assertEqual(window.path_of(QUrl("smb://SERVER/Orders/N26-0700/a%20b.dwg")), str(m / "a b.dwg"))
                self.assertIsNone(window.path_of(QUrl("smb://other/Orders/a.dwg")))
            finally:
                os.environ.pop("XDG_RUNTIME_DIR") if old is None else os.environ.update(XDG_RUNTIME_DIR=old)

    def test_8_command(self):
        r = subprocess.run(["sraka", "--to", str(self.to), str(self.src)], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY", "CADCRAFT_CLI")})
        self.assertEqual(r.returncode, 1)      # one is broken
        self.assertIn("1700-20-01 TRANSPORTER.dwg: 1700-20-01 TRANSPORTER.dxf", r.stdout, r.stderr)
        self.assertIn("BROKEN.dwg: FAILED", r.stdout)
        r = subprocess.run(["sraka"], capture_output=True, text=True, env={"PATH": os.environ["PATH"]})
        self.assertIn("There is no screen here", r.stderr)

    def test_9_starts_from_the_menu(self):
        p = subprocess.Popen(["sraka", str(self.src)], start_new_session=True)
        self.addCleanup(lambda: (p.kill(), p.wait()))
        r = subprocess.run(["xdotool", "search", "--sync", "--onlyvisible", "--pid", str(p.pid), "--name", "^SRAKA$"], capture_output=True, text=True, timeout=20)
        self.assertTrue(r.stdout.strip())


if __name__ == "__main__":
    app = QApplication(sys.argv[:1])
    window.dress(app)
    unittest.main(verbosity=2)
