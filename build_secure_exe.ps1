$ErrorActionPreference = "Stop"

$python = ".\.venv-secure\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Create .venv-secure first: py -m venv .venv-secure"
}

& $python -m pip install -r secure_build_requirements.txt
if ($LASTEXITCODE -ne 0) {
    throw "Could not install Secure Edition build dependencies."
}

& $python .\build_resources\make_icons.py
if ($LASTEXITCODE -ne 0) {
    throw "Could not create the Secure Edition icon."
}

& $python -m PyInstaller `
    --clean `
    --noconfirm `
    --onefile `
    --windowed `
    --name ZirakAI-Secure `
    --icon .\build_resources\icons\secure.ico `
    --version-file .\build_resources\secure_version.txt `
    --collect-all argon2 `
    --collect-all cryptography `
    --hidden-import PySide6.QtNetwork `
    --distpath .\dist\secure `
    --workpath .\build\secure `
    .\secure_launcher.py
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed to build ZirakAI-Secure.exe."
}

$executable = ".\dist\secure\ZirakAI-Secure.exe"
if (-not (Test-Path $executable)) {
    throw "Build finished without creating $executable"
}

Get-Item $executable | Select-Object FullName, Length, LastWriteTime
