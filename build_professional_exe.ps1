$ErrorActionPreference = "Stop"

$requiredFiles = @(
    ".\professional_launcher.py",
    ".\professional_build_requirements.txt",
    ".\zirak_ai_professional\__main__.py",
    ".\zirak_ai_professional\app.py",
    ".\zirak_ai_professional\documents.py",
    ".\zirak_ai_professional\studio.py",
    ".\zirak_ai_free\app.py",
    ".\shared_core\editions.py",
    ".\build_resources\make_icons.py",
    ".\build_resources\professional_version.txt"
)
foreach ($file in $requiredFiles) {
    if (-not (Test-Path $file -PathType Leaf)) {
        throw "Required Professional build input is missing: $file"
    }
}

$python = ".\.venv-professional\Scripts\python.exe"
if (-not (Test-Path $python)) {
    py -3.11 -m venv .venv-professional
    if ($LASTEXITCODE -ne 0) { throw "Could not create the Professional build environment." }
}

& $python -m pip install -r professional_build_requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Could not install Professional build dependencies." }

& $python .\build_resources\make_icons.py
if ($LASTEXITCODE -ne 0) { throw "Could not create the Professional icon." }

& $python -m PyInstaller `
    --clean `
    --noconfirm `
    --onefile `
    --windowed `
    --name ZirakAI-Professional `
    --icon .\build_resources\icons\professional.ico `
    --version-file .\build_resources\professional_version.txt `
    --collect-all openpyxl `
    --collect-all pypdf `
    --collect-all docx `
    --hidden-import PySide6.QtNetwork `
    --distpath .\dist\professional `
    --workpath .\build\professional `
    .\professional_launcher.py
if ($LASTEXITCODE -ne 0) { throw "Professional executable build failed." }

$output = Get-Item .\dist\professional\ZirakAI-Professional.exe
if ($output.Length -le 0) { throw "Professional executable output is empty." }
$output | Select-Object FullName,Length,LastWriteTime
