# Licensing and Third-Party Review Status

**Not legal advice. The source repository contains an MIT License; there is no
separate final customer EULA or commercial edition agreement.**

## Product-license status

- The checked-in `LICENSE` file contains the MIT License for covered source
  code. It is not a publisher-reviewed customer EULA or commercial subscription
  agreement.
- No device-count policy, offline activation format, renewal term, or customer
  support agreement has been established.
- No paid-license enforcement or cryptographic licence-file verification is
  implemented.
- Do not infer the terms for third-party software, Ollama, models, or services
  from Zirak AI's source license, an EXE metadata field, or an edition name.
- Do not claim a commercial perpetual right without the owner's decision and
  legal review.

Before any external release, the product owner and counsel need to decide:

1. The rights and restrictions for Free and each paid edition.
2. Whether Professional is subscription-based, perpetual, or another model;
   its device limit, renewal/cancellation terms, and offline behavior.
3. Secure/Enterprise organization terms, deployment scope, support, update,
   backup/recovery, and liability arrangements.
4. The legal publisher identity, address, governing jurisdiction, privacy
   contact, and support contact.
5. How optional online-service terms and API-provider conditions are
   presented.

## Components requiring review

- **Qt for Python / PySide6:** the currently installed package metadata
  includes Qt Commercial license references. Confirm the selected Qt/PySide
  license and its exact obligations for the intended commercial distribution
  before releasing bundled binaries.
- **NSIS:** verify the exact NSIS version and preserve applicable license
  notices in any product distribution. Review any plugins or assets added to
  the installer separately.
- **Python dependencies:** inventory package versions and their actual
  license texts from the specific build environment; include required notices
  and preserve applicable obligations.
- **Ollama and model weights:** neither is bundled. Review product and
  specific model license/redistribution terms before bundling, naming, or
  marketing compatibility.
- **Professional preview:** the current source uses local Ollama and has no
  Brave Search or Open-Meteo integration. Reassess third-party provider
  terms if online integrations are added in a later build.
- **Fonts, icons, and other assets:** record provenance and license before
  including any third-party resources.

## Activation/security principles

If paid activation is added later, use a documented signed licence format
whose private signing key stays outside the application and build pipeline.
Do not use hidden kill switches, covert monitoring, destructive expiry
behavior, or user-editable settings as proof of entitlement. Design a
documented offline activation and recovery process before Secure/Enterprise
deployment.
