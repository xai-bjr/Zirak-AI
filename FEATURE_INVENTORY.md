# Zirak AI Feature Inventory

**Review date:** 2026-12-16. This records the source available in this checkout,
not a release promise.

## Free Edition (`zirak_ai_free/`)

| Capability | Status | Notes |
|---|---|---|
| PySide6 chat UI | Implemented | Started by `free_launcher.py`. |
| Local Ollama chat and model selection | Implemented | Default endpoint is loopback. |
| Conversation history | Implemented | Local SQLite, stored without encryption. |
| Basic text/CSV context | Implemented | Selected excerpt may be sent with prompts to Ollama. |
| Ollama model download | Implemented | Uses Ollama's configured model registry; network access is required. |
| First-launch creator welcome | Implemented | Displayed once per app profile; the About dialog remains available. |
| Online search/weather | Not included | No online search or weather UI in Free. |

## Secure Edition (`zirak_ai_secure/`)

| Capability | Status | Notes |
|---|---|---|
| Separate UI, data directory, and local accounts | Implemented | Separate from Free edition storage. |
| Fixed loopback Ollama endpoint | Implemented | Proxy use and redirects are disabled. |
| Password authentication, roles, and session expiry | Implemented | Enforced by Secure services. |
| Encrypted chat/account payloads | Implemented | AES-GCM; some SQLite metadata remains visible. |
| Windows DPAPI-protected key | Implemented | Bound to the current Windows user; key loss can make data unrecoverable. |
| Tamper-evident audit chain | Implemented | Not externally anchored; not protection against a privileged local attacker. |
| Secure backup/restore or OS-level network isolation | Not implemented | Secure is not an air gap or security certification. |
| Reproducible Secure EXE build in this checkout | Not available | `secure_launcher.py` and `secure_build_requirements.txt` are absent. |

## Other editions and release readiness

- **Professional:** build inputs referenced by its script are absent from this
  checkout; do not treat it as available to build or install here.
- **Enterprise:** no application is implemented.
- **Distribution:** the Free EXE build is unsigned. No signed production
  release, SBOM, or independent security assessment is established here.
