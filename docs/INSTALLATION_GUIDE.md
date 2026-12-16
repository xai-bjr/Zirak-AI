# Install and Run Zirak AI (Windows Preview)

Zirak AI is an engineering preview. This repository does not currently provide
a signed public installer. The Free Edition can be built from source on
Windows; the Secure and Professional executable build scripts refer to inputs
that are absent from this checkout. See `CURRENT_ARCHITECTURE.md` for those
limitations.

Windows 10/11 is the only supported build target at this time. There is no
native Zirak AI package or tested build process for macOS, Linux, Android, or
iOS. Downloading the source ZIP on those devices only downloads source code;
it does not install a runnable app.

## Requirements

- Windows 10 or later.
- Git and Python 3.11 for a source build.
- Ollama installed separately from [ollama.com/download](https://ollama.com/download).
- A compatible Ollama model. Model sizes and hardware requirements vary; model
  files are not included with Zirak AI.

## Build and launch Free Edition

Open PowerShell and run:

```powershell
git clone https://github.com/xai-bjr/Zirak-AI.git
cd Zirak-AI
.\build_free_exe.ps1
```

Alternatively, download and extract the [source ZIP](https://github.com/xai-bjr/Zirak-AI/archive/refs/heads/main.zip)
and open PowerShell in the extracted `Zirak-AI` folder.

The script creates `.venv-free`, installs the dependencies from
`free_build_requirements.txt`, and builds:

```text
dist\free\ZirakAI-Free.exe
```

Launch that executable. Keep Ollama running, then choose an installed model or
use Zirak AI's model download button. A model download contacts the Ollama
model registry through Ollama; it is not a bundled or offline operation.
For example, enter `deepseek-r1:1.5b` in the model download dialog, wait for
the download to finish, then select that model to chat.

The executable is unsigned. Windows or endpoint protection may warn about
unsigned software. Do not ignore a warning for a binary from an untrusted
source. Building from the reviewed source is the safer preview option.

## Data and edition boundaries

- Free stores conversation history as unencrypted local SQLite data in
  `%LOCALAPPDATA%\Zirak AI Free`.
- Free sends prompts and selected text/CSV excerpts to its Ollama endpoint.
  The default is the local computer, but review Ollama configuration before use.
- Secure Edition source is separate, but the current Secure EXE build script
  cannot run from this checkout because `secure_launcher.py` and
  `secure_build_requirements.txt` are missing. Its source is an engineering
  preview, not a certified secure product.
- Professional's build script also references missing inputs. Enterprise is
  not implemented.

Uninstalling or deleting the app does not necessarily remove chat data.
Back up only what you intend to keep. Deleting the edition's data directory
permanently removes its local history and settings; do not do so unless that is
your intention.

## Preview installers

NSIS scripts are present under `installer/`, but the all-editions
`build_installers.ps1` expects executables for Free, Professional, and Secure.
Because not all edition build inputs are in this checkout, this is not a
reliable one-command installer path. Use the Free executable built above
instead. Do not distribute unsigned preview packages as production releases.
