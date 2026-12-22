$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    $python = '.\.venv\Scripts\python.exe'
    & $python -c "from PIL import Image,ImageOps; ImageOps.pad(Image.open('Archivos/Logo_Safinah.jpeg'),(256,256),color='white').save('app/static/assets/safinah.ico')"
    if ($LASTEXITCODE) { throw 'Error al generar el icono' }
    & $python -m PyInstaller --noconfirm --onefile --windowed --name Safinah --specpath build --icon ../app/static/assets/safinah.ico --version-file ../launcher/version.txt launcher/windows_launcher.py
    if ($LASTEXITCODE) { throw 'Error de compilacion' }
} finally { Pop-Location }
