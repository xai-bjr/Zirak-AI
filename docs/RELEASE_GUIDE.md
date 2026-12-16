# Release Guide — Current State

## Current status

The Free Edition can be built from source on Windows with
`build_free_exe.ps1`. The resulting executable is unsigned and for engineering
evaluation only. The Secure and Professional build scripts reference missing
launcher/requirements files in this checkout. Enterprise is not implemented.

## Before sharing a preview

1. Run `python -m pytest -q`.
2. Build Free from a clean Windows checkout using `build_free_exe.ps1`.
3. Test first launch, local Ollama connection, model selection/download, and
   chat persistence on a clean Windows user profile.
4. Confirm the executable is unsigned and communicate that status plainly.
5. Inspect the distribution file list. Exclude credentials, databases,
   conversations, model weights, backups, caches, virtual environments, and
   diagnostic output.
6. Link the installation and privacy notices and explain local data storage.

## Production release blockers

- Counsel-reviewed product terms and a verified publisher/contact identity.
- Verified licensing and notices for dependencies, fonts, models, Ollama, and
  optional third-party services.
- Signed binaries and installer, verified signing certificate, secure update
  process, provenance, and SBOM.
- Reproducible supported-edition build pipelines and clean-machine tests.
- Independent security review, data retention and recovery plan, supported
  platform/hardware matrix, and incident contact.

Do not interpret a passing test suite or local-first design as proof of
production readiness or security certification.
