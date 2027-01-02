SRAKA - DWG to plain DXF

1. Unpack the whole ZIP, for example on the desktop. It does not work from inside the ZIP.
2. Start SRAKA.exe.
3. Drag DWG drawings, or a whole folder with them, onto the window.
4. Choose the destination folder and click Convert.

What you get for every drawing:
  name.dxf        the sheet as it looks on paper
  name_1-1.dxf    in real size [mm]: from Inventor every view, from other programs the model
A drawing without a sheet gives only name.dxf, in real size.
Under "Views or model 1:1" you can also put the 1:1 part into the same file, beside the sheet, or leave it out.

Your drawing is only read, never changed.

IMPORTANT: a view marked BROKEN VIEW, TOO SHORT is drawn with a piece left out, so it is too short in the 1:1 part.
Do not measure or cut by it. SRAKA does not recognize every such view, so always compare long parts with the drawing.

SRAKA is free software under the GNU AGPL v3 (LICENSE.txt). Its source: https://github.com/M0ti0n/SRAKA

The folder "program" holds Python (PSF license), ezdxf (MIT), numpy (BSD), fonttools (MIT), pyparsing (MIT), typing_extensions (PSF)
and CADCraft (MIT or Apache 2.0; its DWG reader is under MPL 2.0). Their licenses are in their folders. The font of the window is Barlow (OFL).
