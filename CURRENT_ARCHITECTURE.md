# Current Architecture and Secure Edition Boundary

**Review date:** 2026-11-08

## Existing consumer application

The current consumer app is a Python 3.11 / PySide6 desktop application in `zirak_ai/`.

| Area | Current implementation |
|---|---|
| Desktop UI | `zirak_ai/main.py`; PySide6 chat window, conversation history, settings, tools, attachments, and knowledge-folder selection. |
| Model access | `zirak_ai/ollama.py`; Ollama HTTP API clients. The consumer endpoint is configurable and accepts HTTP/HTTPS. |
| Conversation persistence | `zirak_ai/storage.py`; SQLite conversation records with plaintext title/message JSON. |
| Spreadsheet workflow | `zirak_ai/spreadsheet.py`; validates model output, previews workbook content, and saves after user approval. |
| Hybrid public services | `zirak_ai/online_services.py`, `zirak_ai/tool_registry.py`, and `zirak_ai/service_storage.py`; explicit Brave Search/Open-Meteo calls, permission flow, validation, and separate service cache/history. |
| File context | `zirak_ai/main.py`; bounded text/PDF/DOCX/XLSX extraction and recursive, bounded knowledge-folder scanning. |
| Browser experiment | `zirak_ai/browser_workspace.py`; present but not connected to the consumer UI and not validated as a released feature. |
| Dependencies | `requirements.txt`; PySide6, spreadsheet/document/PDF libraries. It does not declare the cryptographic/authentication stack planned for Secure Edition. |

The consumer app remains the only established product. Its storage and settings are not suitable as Secure Edition storage.

## Secure Edition boundary

The Secure Edition is a separate application/package and data root. It must not import or instantiate the consumer `ChatStore`, consumer settings loader, hybrid service clients, browser workspace, or unrestricted file/tool workflows. The initial Secure Edition scope is deliberately limited to:

- strict-offline behavior by default;
- loopback-only Ollama access;
- password authentication with role checks and session expiry;
- encrypted local chat records with a Windows-protected data key;
- minimal, non-content security audit events;
- no online search, browser, file attachments, or arbitrary tool execution.

The initial Secure Edition implementation is isolated in `zirak_ai_secure/` with its own `secure_requirements.txt`. Its first slice contains DPAPI key protection (`crypto.py`), encrypted account/chat persistence and an audit hash chain (`storage.py`), Argon2id authentication and role/session checks (`auth.py`), a fixed loopback policy (`policy.py`), a direct local Ollama client (`ollama.py`), and a minimal separate UI (`main.py`). These controls are an initial implementation, not a finished security product; acceptance tests and operational limitations are tracked in the plan.

## Runtime and packaging facts

- The inspected project environment is Python 3.11.9 with PySide6 6.12.0, openpyxl 3.1.5, pypdf 7.0.0, and python-docx 1.2.0.
- The consumer project’s `models/` folder had no files in the inspected workspace; Ollama and models are external local prerequisites, not bundled assets.
- Separate unsigned Free, Professional, and Secure EXEs and NSIS preview Setup packages are now built. No signed production release, SBOM, or independent security assessment exists.
- `_env_check.py` is a diagnostic probe, not part of application startup; it must not be included in releases.

## Data-flow distinction

### Consumer edition

User prompt and any selected local-file context → configured Ollama endpoint. Explicit web/weather actions may send their selected query/location to public providers after a permission prompt. Chat history and settings are stored locally without encryption.

### Secure Edition (target)

User prompt → Secure Edition policy gate → fixed loopback Ollama endpoint. Persistent chat/account payloads are encrypted before SQLite writes. There are no provider clients or automatic file/tool context paths. “Offline” means this app will not intentionally send prompts to remote services; it is not an OS-level network isolation guarantee. Enforce host firewall policy separately for high-assurance deployments. The encrypted database still contains opaque account/chat identifiers, timestamps, lockout counters, and audit metadata; it is not a fully encrypted SQLite container.
