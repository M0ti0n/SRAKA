# SRAKA

<img src="window/sraka.svg" width="96" alt="SRAKA, a magpie with a gold ring">

A small program for Windows and Linux that turns DWG drawings, from Autodesk Inventor or any other program, into plain DXF: only lines, arcs, circles, texts and
hatches, with no blocks or Inventor objects.

![SRAKA](SRAKA%20image.jpg)

## Install

Download it from [Releases](https://github.com/M0ti0n/SRAKA/releases/latest).

**Windows 10 or 11.** Unpack the whole `SRAKA.zip` and start `SRAKA.exe`. If Windows shows a blue warning, click **More info** and **Run anyway**: the program has no
paid digital signature.

**Ubuntu 24.04 or newer.** Install the `.deb`, then start SRAKA from the menu:

```
sudo apt install ./sraka_0.2.3_amd64.deb
```

Nothing else is needed: Python and [CADCraft](https://github.com/storytold/cadcraft), which opens the DWG, are inside.

## Use

1. Drag DWG drawings, or a whole folder, onto the window. Drawings in subfolders are added too.
2. Choose the **Destination folder**. SRAKA remembers it.
3. Click **Convert**. The drawings are converted one by one. **Stop** stops at once; the drawing that was being converted waits again.

| Drawing | `name.dxf` | `name_1-1.dxf` |
|---|---|---|
| from Inventor | the sheet as it looks on paper | every view in real size [mm], with its name |
| from another program, with a sheet (layout) | the sheet as it looks on paper | the model in real size |
| from another program, only in the model | the model in real size | |

Where the 1:1 part goes is your choice under **Views or model 1:1**, and SRAKA remembers it:

- **Separate file:** in `name_1-1.dxf`, as in the table
- **Same file, beside the sheet:** in `name.dxf`, to the right of the sheet, under the title `VIEWS 1:1` or `MODEL 1:1`. The sheet itself stays at paper scale: measure only in the 1:1 part.
- **None:** only the sheet

With the last two, a `name_1-1.dxf` from an earlier run stays as it was, so it may be out of date.
Several sheets lie side by side. Your drawing is only read, never changed.

| Status | Meaning |
|---|---|
| Converted | everything is fine |
| Converted, please check | the DXF is made, but something needs a look: hold the mouse over the status to see what |
| Failed | no DXF was made; the reason is below |

On Linux it also works without a window, for example on a server:

```
sraka --to /home/me/DXF /home/me/drawings
```

Add `--real-size same` to have all in one file, or `--real-size none` for only the sheet.

## Good to know

- **Long parts from Inventor:** a view that is drawn with a piece left out is **too short** in the 1:1 part, and its name says `BROKEN VIEW, TOO SHORT`. Do not measure or cut by it.
  SRAKA recognizes such a view by its break marks and dimensions, but **not always**, so always compare long parts with the drawing.
- What is hidden in a drawing (layers that are off or frozen) stays hidden, except in drawings from Inventor. An external reference (xref) is left out, and the status says so. Embedded pictures, such as a logo in the title block, are left out too.
- The same drawing converted again replaces its old DXF. Any other file in the destination folder stays; the new one gets a number, `name (2).dxf`.
  To know them, SRAKA writes a property `SRAKA` with a code into its DXF; the path of the drawing cannot be read from it.

## For developers

| Folder | What it is |
|---|---|
| `engine/` | `convert.py`, the converter. It knows nothing of the window and also runs on Linux. |
| `window/` | the window for Windows: C#, WPF, .NET Framework 4.8 |
| `linux/` | the window for Linux: Python, Qt. Both windows look and say the same: change them together. |
| `package.py` | puts the window, Python and CADCraft into `SRAKA.zip` and `sraka_<version>_amd64.deb` |
| `tests/` | tests of the converter, and of the finished programs on Windows and Linux. All drawings in them are made up. |

Every push builds and tests both and keeps them with the run (Actions). Without the window:

```
python engine/convert.py --to results drawing.dwg
```

This needs `pip install -r engine/requirements.txt` (Python 3.13) and `cadcraft-cli` in the PATH or in `CADCRAFT_CLI`.

## License

SRAKA is free software under the [GNU AGPL v3](LICENSE): anyone may use, change and share it, and whoever shares a changed version, or offers it over a network, has to
give its source under the same license. Python, Qt, CADCraft and the font, which are in the packages, keep [their own licenses](linux/copyright).
