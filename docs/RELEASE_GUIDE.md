# Release Guide — Current State

## Current status

The Free preview and Professional source preview are publicly available from
the repository. There is no signed ready-to-install public app download.
Professional can be run from source on Windows, but its Windows executable
build has not been verified from this checkout. Secure's build script
references missing launcher/requirements files. Enterprise is not implemented.

## Before publishing a packaged release

1. Run `python -m pytest -q`.
2. Build Free and Professional from a clean Windows checkout using their build
   scripts; verify both output files and versions.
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
