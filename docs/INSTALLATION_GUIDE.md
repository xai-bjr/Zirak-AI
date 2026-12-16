# Zirak AI Editions — Installation (Engineering Preview)

The current builds and Setup packages are unsigned internal-preview
artifacts, not commercial releases. They do not bundle Ollama or model
weights. Obtain Ollama and a compatible model from their respective providers
and review their licenses separately.

## Build from source

Use Python 3.11+ on Windows from the repository root.

### Free

```powershell
.\build_free_exe.ps1
```

Output: `dist\free\ZirakAI-Free.exe`

### Professional

```powershell
.\build_professional_exe.ps1
```

Output: `dist\professional\ZirakAI-Professional.exe`

For recipients, the versioned per-user installer is
`dist\installers\ZirakAI-Professional-2.0.0-Preview-Setup.exe`. It creates a
Start Menu shortcut, optionally a desktop shortcut, and an uninstaller. The
final installer page can launch the app.

Professional supports the configured Ollama endpoint and optional Brave
Search/Open-Meteo services. Review its privacy disclosure before enabling
external services.

### Secure

```powershell
.\build_secure_exe.ps1
```

Output: `dist\secure\ZirakAI-Secure.exe`. On first launch, create the initial
administrator. The Windows-user-protected data key is not portable to another
account. Every recipient should initialize their own local profile.

### Preview installers

After building the three executables and installing NSIS, run:

```powershell
.\build_installers.ps1
```

This creates separate per-user Setup/uninstall packages under
`dist\installers`. Each app has a distinct install identity and directory.
Uninstall removes the installed program and shortcuts, not its separate user
data directory. Test on a clean Windows profile before providing preview
packages to others.

### Enterprise

No Enterprise application/build exists yet. Do not install or sell the Secure
Edition as Enterprise.

## Running and data locations

- Free data: `%LOCALAPPDATA%\Zirak AI Free`
- Professional data: `%LOCALAPPDATA%\Zirak AI Professional`
- Secure data: `%LOCALAPPDATA%\Zirak AI Secure`
- Legacy consumer data: `%LOCALAPPDATA%\Zirak AI`

Uninstall/package removal must not be used as a substitute for deliberate
data export or deletion. The EXE builds alone do not create an uninstaller;
the separate preview Setup packages do.

## Local model setup

The current development machine used Ollama 0.40.15 with `llama3.2:latest`
(reported 2.0 GB model file). These are environment observations, not pinned or
bundled product versions. Memory and disk requirements depend on the chosen
model and Ollama; test requirements against the target deployment hardware.
