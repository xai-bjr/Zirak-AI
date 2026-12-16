# Zirak AI Feature Inventory

**Review date:** 2026-11-08

Status definitions: **Implemented** means present in the consumer source; **Partial/unverified** means the code exists but its full workflow or quality is not verified; **Not implemented** means no working product implementation was found.

## Consumer edition

| Capability | Status | Notes |
|---|---|---|
| PySide6 desktop chat UI | Implemented | Main application is `zirak_ai/main.py`. |
| Local Ollama chat and model selection | Implemented | Consumer endpoint is configurable; it is not restricted to loopback. |
| Streaming responses and cancellation | Implemented | Ollama stream handling is in `zirak_ai/ollama.py`. |
| Persistent conversation history | Implemented | SQLite, but stored plaintext in `zirak_ai/storage.py`. |
| User settings/themes | Implemented | Settings are not encrypted. |
| PDF/DOCX/XLSX/text attachment extraction | Implemented | Bounded extraction; selected content can be included in model prompts. |
| Knowledge-folder search | Implemented | Local recursive scan with bounded count and file sizes. |
| Spreadsheet generation | Implemented | Structured plan, preview, and user approval before save. |
| Controlled tool registry | Implemented | Validated tools; does not provide unrestricted shell/computer control. |
| Web search and weather | Implemented | Explicit online paths with permission; not available in strict-offline mode. |
| Browser workspace | Partial/unverified | Module exists but is not integrated into the main UI and has not been validated. |
| Authentication / account roles | Not implemented | No login or role boundary in consumer app. |
| Encrypted chat/settings storage | Not implemented | Consumer chat database and settings are plaintext. |
| DPAPI-protected application key | Not implemented | No Secure Edition key lifecycle. |
| Tamper-evident security audit log | Not implemented | No protected security event chain. |
| Secure encrypted backup/restore | Not implemented | No tested process. |
| Signed installer / SBOM / release evidence | Not implemented | No release package or signature verified. |

## Secure Edition initial implementation

| Capability | Status | Notes |
|---|---|---|
| Separate package and data directory | Implemented, smoke-tested | `zirak_ai_secure/`; `%LOCALAPPDATA%\\Zirak AI Secure`, separate dependency file. |
| Fixed loopback Ollama endpoint | Implemented, unit-tested | `policy.py` and `ollama.py` accept only `127.0.0.1:11434`; redirects are disabled and no remote service client is included. |
| First administrator setup and password login | Implemented, unit-tested | Argon2id password hashes; no password recovery/backdoor. |
| Account roles and admin provisioning | Implemented, unit-tested | `admin`, `standard_user`, and `read_only`; server-side service checks. |
| Login throttling and session expiry | Implemented, unit-tested | Five failures trigger a 15-minute lock; sessions expire after 15 minutes idle. |
| DPAPI-protected master key | Implemented, unit-tested | Windows current-user DPAPI; key loss makes stored data unrecoverable. |
| Encrypted chat and account payloads | Implemented, unit-tested | AES-256-GCM field/record encryption; some SQLite metadata remains visible. |
| Security event hash chain | Implemented, unit-tested | Excludes prompts/passwords; hash chain is not externally anchored and cannot defeat a fully privileged local attacker. |
| Separate minimal local-chat UI | Implemented, offscreen smoke-tested | No attachments, browser, online search, or arbitrary tool execution. |
| Installer/signing/SBOM/backup recovery | Not implemented | Must pass the later packaging and release gates before distribution. |
