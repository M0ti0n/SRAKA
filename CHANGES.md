# Changes

## 0.2.3

- the views or the model 1:1 can also lie in the same file, beside the sheet (`--real-size same` for the command); the box of 0.2.2 is now a choice of three
- some Inventor drawings failed with "The converter stopped with an error": fixed
- a view with a piece left out is now also recognized by its break marks; before, one without a fitting dimension was missed
- the names of small views no longer run over each other

## 0.2.2

- the second file, `name_1-1.dxf`, can be switched off: a box in the window, `--no-1-1` for the command

## 0.2.1

- SRAKA has a license: GNU AGPL v3
- the icon in the top bar is 36 px, as in the other apps; the bar stays 46 px high

## 0.2.0

- a version for Linux: a `.deb` with the same window, and the command `sraka --to` for servers
- the window and the guides are in English
- a drawing from another program that has a sheet now also gives its model in real size, `name_1-1.dxf`; before, only the sheet was made
- in drawings from other programs hidden layers stay hidden (before, they were switched on)
- a missing external reference is said

## 0.1.0

The first version with a window. The converter is the earlier `inventor-to-dxf` tool, with these changes:

- the results go into a chosen folder
- a file that SRAKA did not make is never replaced
- a result appears under its name only when it is finished
- objects that are invisible in the drawing are no longer counted as left out
- Python and CADCraft 0.22.1 are in the ZIP, so nothing has to be installed
