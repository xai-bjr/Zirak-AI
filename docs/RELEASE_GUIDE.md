# Release Guide — Current State

## Current permitted status

Internal engineering evaluation only. Free, Professional, and Secure are
separate applications/build targets with unsigned preview Setup packages.
These installers are not commercial releases. Enterprise has no app build.
Publisher/license agreements, Qt distribution review, and signing/trust
inputs remain unresolved.

## Before every internal pilot

1. Run `python -m pytest -q` and `python -m compileall -q zirak_ai zirak_ai_free zirak_ai_secure shared_core tests`.
2. Build each supported edition from its own build script and environment.
3. Build the three preview installers with `build_installers.ps1`.
4. Confirm EXE and installer product name/version/icon, file hash, and digital-signature
   status.
5. Exercise first launch, install/side-by-side behavior, uninstall/data
   preservation, and the intended local Ollama/model on a clean Windows
   account.
6. Inspect the distribution archive contents; keep models, credentials,
   personal data, databases, and diagnostic reports out.
7. Deliver SHA-256 checksums via a separately trusted channel.
8. State clearly that the build is unsigned and not security-certified.

## Production release blockers

- Counsel-approved per-edition agreements and publisher identity.
- Verified Qt/PySide, NSIS, and third-party notices/redistribution
  rights.
- Signed binaries and installer, verified signing certificate, secure update
  process, and provenance.
- Clean-machine and side-by-side installation/uninstallation tests for every
  released edition, including preserving user data by default.
- Secure backup/restore, data-retention controls, independent security review,
  SBOM, and supported platform/hardware matrix.
- Enterprise central management, deployment profiles, and customer
  authorization/testing.

Do not interpret an internal build as completion of any production gate above.
