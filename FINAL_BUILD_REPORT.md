# Zirak AI Product Family — Build Report

**Build date:** 2026-11-10  
**Status:** Internal engineering preview only; not a commercial or security-certified release.

## Edition outputs

| Edition | Version | Executable | Setup / uninstaller | Model bundled |
|---|---:|---|---|---|
| Free | 0.1.0 | `dist\free\ZirakAI-Free.exe` — 47,919,432 bytes, unsigned | `dist\installers\ZirakAI-Free-Preview-Setup.exe` — 47,626,429 bytes, unsigned | No |
| Professional | 2.0.0 | `dist\professional\ZirakAI-Professional.exe` — 55,925,543 bytes, unsigned | `dist\installers\ZirakAI-Professional-2.0.0-Preview-Setup.exe` — 55,559,275 bytes, unsigned | No |
| Secure | 0.1.0 | `dist\secure\ZirakAI-Secure.exe` — 51,825,800 bytes, unsigned | `dist\installers\ZirakAI-Secure-Preview-Setup.exe` — 51,513,643 bytes, unsigned | No |
| Enterprise | — | Not implemented | Not built | No |

Ollama itself and all model weights must be installed separately. Hardware and
memory requirements vary with the recipient's selected model and settings;
the supported hardware floor has not been established.

## SHA-256

| File | SHA-256 |
|---|---|
| `ZirakAI-Free.exe` | `3D647F1DE83F4FB88CA5D5D6B333421A378A9CB553014CA510B3180AB0141CFB` |
| `ZirakAI-Professional.exe` | `860F2939F7034B7A0B011A6B1B3C5132DA75276CEAFD033F89A00C7DD6534363` |
| `ZirakAI-Secure.exe` | `687885E10B1E0747D8A713B5BB4C901F6177A3673E9D0E7843C9F23AE54A3E6D` |
| `ZirakAI-Free-Preview-Setup.exe` | `13225A1164D569533AC9225FC4B9A0AD16F29715C77D1E0236D17EF19CD21A12` |
| `ZirakAI-Professional-2.0.0-Preview-Setup.exe` | `7C1EB737F326EC7EC493C15B3D8617B094BD00170DFAB1B11F28155FFDD87872` |
| `ZirakAI-Secure-Preview-Setup.exe` | `9797DF51B92915B40C83BABCE97162B2C416AD08AE3D179B8F04EDEF96A5D7A3` |

The generated `dist\release\SHA256SUMS.txt` records the source archive,
all six executables/installers, and the combined preview ZIP. All binaries
and installers are unsigned; verify hashes through a separately trusted
channel before use.

## Verification completed

- Python 3.11.9 build environment on Windows.
- Full automated test suite: **36 passed**.
- `compileall` passed for `shared_core`, all three app packages, and tests.
- Professional UI smoke test verified the Ollama model-storage menu, folder
  chooser, and saved-setting confirmation.
- Local mock-server test verified the Ollama streaming `/api/pull` request,
  progress updates, model-tag validation, and edition restrictions.
- Connected to local Ollama: Free and Professional both discovered
  `deepseek-r1:1.5b` and `llama3.2:latest`; pulling the already-installed
  DeepSeek model returned Ollama's successful streamed status sequence.
- A fresh, isolated Ollama server using the configured moved model directory
  listed `deepseek-r1:1.5b`, `llama3.2:latest`, and `qwen2.5:1.5b`.
- The Professional executable and installer were rebuilt with model-storage
  configuration. The executable launched successfully in an isolated profile,
  and the installer passed a silent install/uninstall smoke test.
- Free and Secure were not rebuilt for this storage-setting change; their
  existing builds use the same local Ollama server and will see its models
  after it is restarted.
- EXE and installer product names, versions, sizes, hashes, and unsigned
  signature status were recorded above.
- The Professional executable was reduced from 267,344,596 bytes to
  55,912,005 bytes by relying on PyInstaller's Qt module hooks instead of
  bundling every unused PySide6 module.

These are local smoke tests, not clean-machine, organization, or
security-assessment results.

On the development PC, the current Windows user's `OLLAMA_MODELS` setting is
`D:\Xai Folder & Backup\Zirak AI\.ollama\models`. That folder contains the
DeepSeek, Llama, and Qwen models. The already-running Ollama server keeps its
previous model directory until fully quit and restarted. The original C-drive
model copy was preserved; verify the new server's model list before removing
that duplicate.

## Product and release boundaries

- Free, Professional, and Secure have separate launchers, build outputs,
  product branding, install identities, and user-data paths.
- The edition registry gates implemented features; it is not license
  activation and is not sufficient to prevent binary tampering.
- Free is a basic local-chat app with model download. Professional is the
  productivity workspace with model download. Secure is a separate early
  local-workspace preview; its unsupported Documents, Knowledge, Spreadsheet,
  Backup, and Configuration pages are labeled unavailable, and it does not
  download models. Enterprise has no
  application, central administration, or deployment-profile implementation.
- No final customer license, publisher/legal identity, Qt/PySide distribution
  review, third-party notices, code-signing certificate, SBOM, or update
  process is in place. The terms and privacy documents are explicit drafts.
- Secure Edition is not certified, OS-level air-gapped, or suitable as a
  regulated-data vault.

## Sharing and GitHub

No GitHub remote or authenticated GitHub session is available in this
environment. No repository was created, pushed, or shared, and no
collaborators were invited. The source and installer scripts are included in
the local source archive; publish only to an owner-selected private
repository after signing in and verifying the authorized collaborator list.
