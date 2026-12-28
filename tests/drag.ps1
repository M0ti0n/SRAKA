# A small window from which files can be dragged with the mouse, as from Explorer. For tests/test_window.py.
param([string]$ListFile)
Add-Type -AssemblyName System.Windows.Forms
$files = [string[]](Get-Content -Encoding UTF8 $ListFile)
$f = New-Object System.Windows.Forms.Form -Property @{ Text = "DRAG FROM HERE"; Width = 200; Height = 200; StartPosition = "Manual"; Left = 0; Top = 0; TopMost = $true }
$f.Add_MouseDown({ [void]$f.DoDragDrop((New-Object System.Windows.Forms.DataObject([System.Windows.Forms.DataFormats]::FileDrop, $files)), "Copy") })
[void]$f.ShowDialog()
