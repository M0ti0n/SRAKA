"""Made-up drawings for the tests: no real drawing is in this repository.

inventor(path)   a DXF as CADCraft gives it for an Inventor DWG: every view is Inventor's own object, all lie on top of each other in the model
plain(path)      an ordinary drawing: a plate with a hole, only in the model
with_sheet(path) the same with a sheet that shows it 1:5
dwg(dxf, path)   the DWG of a DXF, made by CADCraft
"""
import subprocess
import sys
from pathlib import Path

import ezdxf

sys.path.insert(0, str(Path(__file__).parents[1] / "engine"))
import convert


def arrow(block, tip, way):
    """A filled arrowhead that points along `way` (1 or -1)."""
    x, y = tip
    h = block.add_hatch(color=7)
    h.paths.add_polyline_path([(x, y), (x - way * 3, y + 0.5), (x - way * 3, y - 0.5)], is_closed=True)


def inventor(path, says=400, spline=False, marks=False, names=("PLATE", "DISC"), small=False):
    """Two views in one place: a plate 400 x 200 with a hole of 50, and a round part of 100. `says` is what the dimension under the plate says."""
    doc = ezdxf.new("R2018", setup=True)
    doc.units = ezdxf.units.MM
    plate, disc = doc.blocks.new(names[0]), doc.blocks.new(names[1])
    if small:
        plate.add_lwpolyline([(-5, -5), (5, -5), (5, 5), (-5, 5)], close=True)
    else:
        plate.add_lwpolyline([(-200, -100), (200, -100), (200, 100), (-200, 100)], close=True)
        plate.add_circle((50, 0), 25)
    if marks:      # as Inventor draws a piece that is left out
        for x in (-60, -40):
            plate.add_lwpolyline([(x, -110), (x, -8), (x + 6, -5), (x - 6, 5), (x, 8), (x, 110)])
    disc.add_circle((0, 0), 50)
    if spline:
        disc.add_spline([(-20, 0), (0, 10), (20, 0)])
    for name, part in (("X_Sheet_VIEW1", names[0]), ("X_Sheet_VIEW2", names[1])):
        doc.blocks.new(name).add_blockref(part, (0, 0))
    lay = doc.layout("Layout1")
    lay.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm")
    msp, views = doc.modelspace(), []
    for name, at, size, high in (("X_Sheet_VIEW1", (120, 150), (220, 120), 240), ("X_Sheet_VIEW2", (320, 150), (60, 60), 120)):
        v = lay.add_viewport(at, size, (0, 0), high)   # the plate and the disc 1:2
        v.dxf.status = 2
        views.append(msp.add_blockref(name, (0, 0)).dxf.handle)
    d = doc.blocks.new("DIM1")
    d.add_mtext(str(says), dxfattribs={"insert": (120, 85), "char_height": 3})
    d.add_line((20, 80), (220, 80))
    arrow(d, (20, 80), -1), arrow(d, (220, 80), 1)
    lay.add_blockref("DIM1", (0, 0))
    lay.add_text("PART 1700-10-01", dxfattribs={"insert": (300, 20), "height": 5})
    doc.saveas(path)
    lines, out, i = Path(path).read_text("utf-8").split("\n"), [], 0
    while i + 1 < len(lines):   # what ezdxf calls an INSERT, Inventor writes as its own object
        if lines[i].strip() == "0" and lines[i + 1].strip() == "INSERT" and any(lines[j].strip() == "5" and lines[j + 1].strip() in views for j in range(i + 2, i + 8, 2)):
            j = i + 2
            while lines[j].strip() != "0":
                j += 2
            out += ["  0", "ACDBVIEWREPBLOCKREFERENCE", *lines[i + 2:j], "100", "AcDbViewRepBlockReference", " 70", "     1"]
            i = j
        else:
            out += lines[i:i + 2]
            i += 2
    Path(path).write_text("\n".join(out + lines[i:]), "utf-8")
    return Path(path)


def with_sheet(path):
    """As drawn in AutoCAD: the model in real size with a block, a hidden layer and a missing xref, and a sheet A4 that shows it 1:5 in a frame."""
    doc = ezdxf.readfile(plain(path))
    msp = doc.modelspace()
    doc.layers.add("OFF").off(), doc.layers.add("FROZEN").freeze()
    slot = doc.blocks.new("SLOT")
    slot.add_circle((0, 0), 6)
    msp.add_blockref("SLOT", (30, 50)), msp.add_blockref("SLOT", (270, 50))
    msp.add_blockref("SLOT", (60, 50), dxfattribs={"layer": "FROZEN"})
    msp.add_circle((90, 50), 7, dxfattribs={"layer": "OFF"})
    lay = doc.layout("Layout1")
    lay.page_setup(size=(297, 210), margins=(0, 0, 0, 0), units="mm")
    lay.add_lwpolyline([(5, 5), (292, 5), (292, 205), (5, 205)], close=True)
    lay.add_viewport((150, 120), (100, 60), (150, 50), 300).dxf.status = 2
    doc.saveas(path)
    return Path(path)


def plain(path):
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (300, 0), (300, 100), (0, 100)], close=True)
    msp.add_circle((150, 50), 20)
    msp.add_text("PLATE Š Č Ž", dxfattribs={"insert": (10, 10), "height": 5})
    doc.saveas(path)
    return Path(path)


def dwg(dxf, path):
    r = subprocess.run([convert.cadcraft(), "convert", str(dxf), str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode or not Path(path).exists():
        raise SystemExit("CADCraft made no DWG: " + r.stderr)
    return Path(path)
