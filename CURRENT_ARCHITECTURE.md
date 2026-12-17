# Current Architecture and Repository Layout

**Review date:** 2026-12-17

## Repository map

| Path | Responsibility |
|---|---|
| `index.html` | Static project website, installation overview, creator story, and disclosures. |
| `zirak_ai_free/` | Free desktop UI, local Ollama client, and plaintext SQLite chat history. |
| `zirak_ai_professional/` | Professional workspace, interactive 3D preview, code-task profiles, and bounded document extraction. |
| `zirak_ai_secure/` | Separate early Secure UI, local authentication, encryption, network policy, and storage. |
| `shared_core/` | Edition registry, Ollama model utilities, shared storage helpers, and first-launch creator notice. |
| `tests/` | Unit and behavior tests for edition policies, storage, Ollama helpers, and Secure services. |
| `installer/` | NSIS templates for per-edition Windows preview installers. |
| `build_resources/` | Version metadata, icons, and icon-generation helper used by Windows builds. |
| `docs/` | Installation, privacy, terms, licensing, distribution, and release documentation. |
| `build_*.ps1` | Windows executable and installer build entry points. |

Generated executables and build intermediates belong in the ignored `dist/`
and `build/` directories. User databases belong in per-edition directories
under `%LOCALAPPDATA%`, not in the source tree. Do not put credentials, model
weights, or private user data in Git.

## Free Edition

`free_launcher.py` starts the PySide6 UI in `zirak_ai_free/app.py`. The app
uses the local Ollama API, supports local text/CSV context and model downloads,
and stores conversation history as plaintext SQLite under
`%LOCALAPPDATA%\Zirak AI Free`. A selected document excerpt and each prompt
are sent to the configured Ollama service; the default service is local.

## Professional public source preview

`professional_launcher.py` and `zirak_ai_professional/` provide a distinct
Professional window, model policy, and data directory at
`%LOCALAPPDATA%\Zirak AI Professional`. It reuses the local Ollama chat and
conversation UI, with TXT/MD/CSV/PDF/DOCX/XLSX text extraction bounded to
1.5 MB input files and 24,000 context characters. The workspace includes a
local interactive 3D primitive viewer and task profiles that guide a single
Ollama model toward application logic, web UI, Three.js, desktop, native, or
Java-service code. The Model Management view reads installed model names and
sizes from the Ollama API, presents approximate memory guidance, and uses the
existing asynchronous pull worker for downloads. Custom model locations are
handled by Ollama's `OLLAMA_MODELS` setting, not by direct filesystem scans.
Streaming output appends tokens incrementally to avoid re-rendering the full
transcript on every token. It does not execute generated code. Professional
now has a three-column workspace with searchable recent conversations, quick
actions, appearance controls, and a privacy inspector. It does not yet
implement web search, weather, spreadsheet generation, app locking, history
encryption, or payment entitlements. Its source is public; the Windows build
uses `professional_build_requirements.txt` and `build_professional_exe.ps1`,
but that Windows executable has not been verified from this Linux checkout.

## Secure Edition

`zirak_ai_secure/` is deliberately separate from Free. It has a fixed
loopback-only Ollama policy, local account and role checks, AES-GCM protected
payloads, and a Windows DPAPI-protected key. Database metadata remains visible,
and these app-level controls are not an OS-level network isolation guarantee,
security certification, or protection from a privileged local attacker.

## Build and release status

The Free Windows executable build is defined by `build_free_exe.ps1` and its
`free_build_requirements.txt` manifest. The Secure source package exists, but
its checked-in executable build script currently references
`secure_launcher.py` and `secure_build_requirements.txt`, which are not present
in this checkout. Professional now has source and requirements, but has not
been built on Windows from this checkout.

No Enterprise app exists. Current preview executables/installers are unsigned;
the project has no verified production release, SBOM, or independent security
assessment. See `docs/RELEASE_GUIDE.md` before distributing a build.
