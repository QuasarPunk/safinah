$root = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $root 'dist\Safinah.exe'
if (!(Test-Path -LiteralPath $exe)) { throw 'Compilar primero' }
$link = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Safinah.lnk'
if (Test-Path -LiteralPath $link) { throw 'El acceso directo ya existe' }
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
$shortcut.TargetPath = $exe
$shortcut.WorkingDirectory = $root
$shortcut.Save()
