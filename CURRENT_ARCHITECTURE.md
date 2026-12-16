# Current Architecture and Repository Layout

**Review date:** 2026-12-16

## Repository map

| Path | Responsibility |
|---|---|
| `index.html` | Static project website, installation overview, creator story, and disclosures. |
| `zirak_ai_free/` | Free desktop UI, local Ollama client, and plaintext SQLite chat history. |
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
in this checkout. The Professional build script similarly references missing
launcher and requirements files. Do not describe those two executable builds
as reproducibly buildable from this checkout until their inputs are restored.

No Enterprise app exists. Current preview executables/installers are unsigned;
the project has no verified production release, SBOM, or independent security
assessment. See `docs/RELEASE_GUIDE.md` before distributing a build.
