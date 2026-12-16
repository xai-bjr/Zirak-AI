$ErrorActionPreference = "Stop"

$compiler = Get-Command makensis.exe -ErrorAction SilentlyContinue
if (-not $compiler) {
    $compilerCandidates = @(
        (Join-Path $env:ProgramFiles "NSIS\makensis.exe"),
        (Join-Path ${env:ProgramFiles(x86)} "NSIS\makensis.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\NSIS\makensis.exe")
    )
    $compilerPath = $compilerCandidates |
        Where-Object { Test-Path -LiteralPath $_ } |
        Select-Object -First 1
    if (-not $compilerPath) {
        throw "NSIS was not found. Install NSIS, then rerun this script."
    }
} else {
    $compilerPath = $compiler.Source
}

$root = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$products = @(
    @{ Name = "Free"; Executable = "dist\free\ZirakAI-Free.exe"; Script = "installer\ZirakAI-Free.nsi" },
    @{ Name = "Professional"; Executable = "dist\professional\ZirakAI-Professional.exe"; Script = "installer\ZirakAI-Professional.nsi" },
    @{ Name = "Secure"; Executable = "dist\secure\ZirakAI-Secure.exe"; Script = "installer\ZirakAI-Secure.nsi" }
)
$outputDirectory = Join-Path $root "dist\installers"
New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
Push-Location $root

try {
    foreach ($product in $products) {
        $executable = Join-Path $root $product.Executable
        if (-not (Test-Path -LiteralPath $executable)) {
            throw "$($product.Name) executable is missing. Build it before building installers: $executable"
        }

        & $compilerPath /V2 /NOCD $product.Script
        if ($LASTEXITCODE -ne 0) {
            throw "$($product.Name) preview installer compilation failed."
        }
    }
} finally {
    Pop-Location
}

Get-ChildItem -LiteralPath $outputDirectory -Filter "*-Preview-Setup.exe" |
    Select-Object Name, Length, LastWriteTime
