# Install and Run Zirak AI (Windows Preview)

Zirak AI is an engineering preview. This repository does not currently provide
a signed public installer. Free and Professional can be launched from source
on Windows; the Secure executable build script still refers to inputs absent
from this checkout. See `CURRENT_ARCHITECTURE.md` for limitations.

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

## Run the public Professional source preview

Professional adds bounded PDF, DOCX, and XLSX context, an interactive local
3D primitive viewer, and programming task profiles. On Windows, create its own
environment and run:

```powershell
py -3.11 -m venv .venv-professional
.\.venv-professional\Scripts\python.exe -m pip install -r professional_build_requirements.txt
.\.venv-professional\Scripts\python.exe -m zirak_ai_professional
```

The public preview is source-only; the Windows executable has not been
verified. To attempt a local unsigned executable build:

```powershell
.\build_professional_exe.ps1
```

It should write `dist\professional\ZirakAI-Professional.exe`. The current
Professional preview does not implement web search, weather, spreadsheet
generation, paid entitlement, or signed release packaging. Prompts and
selected excerpts go only to local Ollama at `127.0.0.1:11434`; chat history
is plaintext in `%LOCALAPPDATA%\Zirak AI Professional`. App lock and history
encryption are not available. Task profiles guide a single local model;
generated code is not executed by the 3D preview. Do not use this preview for
sensitive data.

The **Model Management** workspace lists models reported by Ollama, shows
available size metadata and cautious system-RAM guidance, and supports model
downloads with progress and cancellation. The app asks the Ollama server for
its model list, so it also reflects a custom model directory configured for
that server with `OLLAMA_MODELS` (for example
`D:\Xai Workspace\LLMs Models`). Configure the variable for the Ollama service
before starting/restarting Ollama; Zirak AI does not search arbitrary folders
or change server storage. Keep disk space available for the model download;
CPU/iGPU inference and long contexts may be slower or need more memory.

## Data and edition boundaries

- Free stores conversation history as unencrypted local SQLite data in
  `%LOCALAPPDATA%\Zirak AI Free`.
- Free sends prompts and selected text/CSV excerpts to its Ollama endpoint.
  The default is the local computer, but review Ollama configuration before use.
- Secure Edition source is separate, but the current Secure EXE build script
  cannot run from this checkout because `secure_launcher.py` and
  `secure_build_requirements.txt` are missing. Its source is an engineering
  preview, not a certified secure product.
- Enterprise is not implemented. Secure's executable build inputs remain
  missing.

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
