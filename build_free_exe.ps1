$ErrorActionPreference = "Stop"

$python = ".\.venv-free\Scripts\python.exe"
if (-not (Test-Path $python)) {
    py -3.11 -m venv .venv-free
    if ($LASTEXITCODE -ne 0) { throw "Could not create the Free build environment." }
}

& $python -m pip install -r free_build_requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Could not install Free build dependencies." }

& $python .\build_resources\make_icons.py
if ($LASTEXITCODE -ne 0) { throw "Could not create the Free icon." }

& $python -m PyInstaller `
    --clean `
    --noconfirm `
    --onefile `
    --windowed `
    --name ZirakAI-Free `
    --icon .\build_resources\icons\free.ico `
    --version-file .\build_resources\free_version.txt `
    --hidden-import PySide6.QtNetwork `
    --distpath .\dist\free `
    --workpath .\build\free `
    .\free_launcher.py
if ($LASTEXITCODE -ne 0) { throw "Free executable build failed." }

Get-Item .\dist\free\ZirakAI-Free.exe | Select-Object FullName,Length,LastWriteTime
