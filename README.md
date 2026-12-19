# Zirak AI

Zirak AI is a Windows desktop AI project built around local Ollama models. This
repository contains a working Free preview app, a public Professional source
preview, an early Secure Edition, shared model/edition utilities, build assets,
and project documentation. It is an engineering preview, not a signed or
security-certified product.

## Downloads by device

There is no signed, ready-to-install public app download yet. The GitHub
source ZIP is source code, not an installer. The available build scripts target
Windows 10/11.

### Windows 10/11

1. Install [Python 3.11](https://www.python.org/downloads/),
   [Git](https://git-scm.com/downloads), and
   [Ollama for Windows](https://ollama.com/download/windows).
2. Either clone the repository below or download and extract the
   [source ZIP](https://github.com/xai-bjr/Zirak-AI/archive/refs/heads/main.zip).
3. Open PowerShell in the `Zirak-AI` folder and run:

   ```powershell
   .\build_free_exe.ps1
   ```

4. Open `dist\free\ZirakAI-Free.exe`. In Zirak AI, select **Download model**,
   enter an Ollama model tag (for example `deepseek-r1:1.5b`), wait for the
   download, then choose that model to chat.

The app build is unsigned. Only build/run source you trust. Ollama/model
downloads require internet access and use extra disk space. Read the
[installation guide](docs/INSTALLATION_GUIDE.md) and
[privacy notice](docs/PRIVACY_POLICY.md) before use.

### macOS, Linux, Android, and iOS

There is no official Zirak AI package or supported build process for these
platforms yet. You can download the source ZIP to inspect it, but it is not a
ready-to-run app. Do not use the Windows EXE or PowerShell build script on
these devices. Ollama availability on a platform does not mean Zirak AI itself
is available there.

Check [GitHub Releases](https://github.com/xai-bjr/Zirak-AI/releases) for
official packages when they are published; do not download purported
Zirak AI installers from third-party websites.

## Try Zirak AI Free

There is no signed public installer in this repository. To build and run the
Free preview on Windows:

1. Install Git, Python 3.11, and Ollama from their official sources.
2. Clone this repository and open PowerShell in its directory:

   ```powershell
   git clone https://github.com/xai-bjr/Zirak-AI.git
   cd Zirak-AI
   ```

3. Build the app. The script creates an isolated Python environment and
   installs its declared build dependencies:

   ```powershell
   .\build_free_exe.ps1
   ```

4. Start `dist\free\ZirakAI-Free.exe`, then select or download a compatible
   Ollama model in the app.

The Free preview executable is unsigned and may trigger Windows security
warnings. Only run software you have obtained from a source you trust; do not
bypass security warnings for an unknown binary.

## Professional source preview

The local Professional preview can be started on Windows 10/11 with Python
3.11 and Ollama:

```powershell
py -3.11 -m venv .venv-professional
.\.venv-professional\Scripts\python.exe -m pip install -r professional_build_requirements.txt
.\.venv-professional\Scripts\python.exe -m zirak_ai_professional
```

To build its unsigned Windows executable, run
`.\build_professional_exe.ps1`; output is
`dist\professional\ZirakAI-Professional.exe`. This local preview adds bounded
PDF/DOCX/XLSX context, an interactive local 3D primitive preview, and code-task
profiles for application logic, web UI, Three.js scenes, desktop apps, native
code, and Java services. A Model Management workspace lists models reported by
Ollama, shows model-size/RAM guidance, and supports downloads with progress.
The installed model list follows the Ollama server's configured storage,
including custom `OLLAMA_MODELS` paths. Profiles guide one local Ollama model;
they are not separate agents. The 3D panel does not execute generated code or
alter project files. Web search, weather, spreadsheet generation, signed
packaging, and paid-entitlement verification are not implemented. Professional
source is publicly available, but its Windows executable has not been verified.
Chat history is plaintext, app locking/encryption are unavailable, and
Professional data is stored separately from Free.

## Project layout

```text
index.html             Project website
zirak_ai_free/         Free edition UI, Ollama client, and local chat storage
zirak_ai_secure/       Separate early Secure Edition UI and security services
shared_core/           Edition policies, model helpers, and shared UI notices
installer/             NSIS scripts for preview setup packages
build_resources/       Version metadata and edition icons
tests/                 Automated tests for supported modules
docs/                  Installation, architecture, privacy, terms, and release docs
build_*.ps1            Windows executable build scripts
```

Free chat history is stored locally without encryption. Secure Edition has
separate storage and stricter networking policies, but it is still an early
preview and is not an OS-level air gap or a security certification. Ollama and
model weights are separate downloads with their own terms.

## Project and creator

Zirak AI is an independent software project focused on making local AI workflows
more accessible and practical. The project welcomes constructive feedback,
careful testing, and contributions that improve reliability, usability, and
documentation.

## More information

- [Installation guide](docs/INSTALLATION_GUIDE.md)
- [Current architecture](CURRENT_ARCHITECTURE.md)
- [Privacy and data-flow notice](docs/PRIVACY_POLICY.md)
- [Terms of use draft](docs/TERMS_OF_USE.md)
- [Third-party licensing notes](docs/LICENSING_GUIDE.md)
- [Release status](docs/RELEASE_GUIDE.md)
- [GitHub releases](https://github.com/xai-bjr/Zirak-AI/releases)
