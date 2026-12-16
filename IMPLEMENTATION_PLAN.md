# Zirak AI Secure Edition — Implementation Plan

**Status date:** 2026-11-08
**Product decision:** Build a distinct Secure Edition and preserve the existing consumer edition unchanged.

## Completed preparation

- [x] Confirmed the workspace is not a Git repository; a branch cannot be created here.
- [x] Created and verified a source-only baseline archive at `backups/zirak-ai-pre-secure-20261108-201423.zip`. The archive contains source/docs/tests and excludes the virtual environment and model assets.
- [x] Wrote the initial audit, architecture boundary, and feature inventory.

## Phases and acceptance gates

### Phase 1 — Separate foundation

- Create an isolated Secure Edition package and dependency set.
- Enforce loopback-only Ollama URLs in the Secure Edition service boundary.
- Add Windows DPAPI-protected key storage and authenticated encryption for persisted records.
- Add password authentication, role checks, login throttling, and inactivity expiry.
- Add a minimal security audit chain that never records prompts or message bodies.
- Acceptance: unit tests cover endpoint rejection, key protection, encryption/tamper detection, account roles, lockout, and audit-chain verification; secure app starts independently of consumer UI and hybrid services.
- Current status: initial implementation and 13 focused Secure Edition tests pass; the separate Qt UI and a real local Ollama chat/save flow were smoke-tested offscreen. Manual profile/install testing and independent security review remain. This is not release-ready.

### Phase 2 — Secure local-chat workflow

- Add a separate first-run admin setup/login flow and chat window.
- Use only the Secure Edition encrypted store and fixed loopback Ollama service.
- Do not add attachments, browser, online search, remote endpoints, or model-directed computer access.
- Acceptance: end-to-end offscreen UI test and a manual Windows test with Ollama stopped/started; verify a prompt cannot reach non-loopback hosts.

### Phase 3 — Threat model and hardening

- Define assets, adversaries, trust boundaries, recovery model, and residual risks.
- Review session lifecycle, error handling, file permissions, database journaling, updates, and local process access.
- Add encrypted backup/restore only after key recovery semantics are designed.
- Acceptance: independent security review; resolve findings or publish a documented exception before release.

### Phase 4 — Windows packaging and operational documentation

- Build a clean, reproducible Windows package and installer; exclude probes, development tools, and consumer data.
- Add legal notices, third-party licenses, SBOM, release checksums, and signing workflow.
- Document Ollama/model installation, firewall guidance, data location, backup/recovery, uninstall, and known limitations.
- Acceptance: clean-machine installation/uninstallation test, offline smoke test, signature verification, and artifact inventory.

### Phase 5 — Release readiness

- Run unit/integration/UI tests, dependency and malware scans, and independent review against the release candidate.
- Publish only claims supported by evidence; do not claim certification or air-gapped operation without corresponding assessment.
- Acceptance: all release gates signed off, evidence archived, and no unresolved critical/high findings.

## Current release blockers

- The Secure Edition foundation and automated tests exist; it has not passed manual end-to-end testing on a clean Windows profile or independent security review.
- No installer, backup/recovery design, signing, SBOM, legal package, or independent assessment exists.
- No backup/recovery design, installer, signing, SBOM, legal package, or independent assessment exists.
- The existing consumer edition must not be represented as Secure Edition or used to satisfy the above controls.
