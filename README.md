# SRAKA

<img src="window/sraka.svg" width="96" alt="SRAKA, a magpie with a gold ring">

A small Windows program that turns DWG drawings, also those saved by Autodesk Inventor, into plain DXF: only lines, arcs, circles, texts and hatches, with no
blocks or Inventor objects. Drag drawings or a whole folder onto the window, choose where the results go, and press **Pretvori**.

For every drawing it makes

| File | What is in it |
|---|---|
| `name.dxf` | the sheet as it looks on paper; several sheets lie side by side |
| `name_1-1.dxf` | every Inventor view in real size [mm], with its name on the layer `VIEW_NAME` |

An ordinary DWG, without Inventor views, gives only the first one. The DWG is only read.

**How to use it** (in Slovenian): [NAVODILA.md](NAVODILA.md)

## Good to know

- Windows 10 or 11, 64-bit. Nothing has to be installed: Python and [CADCraft](https://github.com/storytold/cadcraft), which opens the DWG, are in the ZIP.
- A view that is drawn with a piece left out is too short in `name_1-1.dxf`. SRAKA recognizes it by its dimensions and says so, but not always.
- A file in the destination folder that SRAKA did not make is never replaced; the new one gets a number, `name (2).dxf`. The results of the same drawing are replaced.
  To know them, SRAKA writes a property `SRAKA` with a code into its DXF; the path of the drawing cannot be read from it.

## For developers

| Folder | What it is |
|---|---|
| `engine/` | `convert.py`, the converter. It knows nothing of the window and also runs on Linux. |
| `window/` | the window: C#, WPF, .NET Framework 4.8 |
| `package.py` | puts the window, Python and CADCraft into one folder and a ZIP |
| `tests/` | tests of the converter, and of the finished program on Windows. All drawings in them are made up. |

Every push builds, tests and keeps `SRAKA.zip` with the run (Actions). Without the window:

```
python engine/convert.py --to results drawing.dwg
```

This needs `pip install -r engine/requirements.txt` (its hashes are for Windows and Python 3.13) and `cadcraft-cli` in the PATH or in `CADCRAFT_CLI`.
