# Zirak AI Product Family — Current Capability Comparison

**Status:** Engineering preview, 2026-11-09. This table describes what is
implemented in this checkout, not a sales promise or an entitlement contract.

| Capability | Free | Professional | Secure | Enterprise |
|---|---|---|---|---|
| Separate application | Implemented | Existing full workspace, separate entry point | Implemented | Not implemented |
| Local Ollama chat | Yes, loopback only | Yes, configurable endpoint | Yes, fixed IPv4 loopback endpoint | Not available |
| Local model selection | Yes | Yes | Yes | Not available |
| In-app Ollama model download | Yes, cancellable streamed pull | Yes, cancellable streamed pull | No; local installed-model inventory only | Not available |
| Ollama model storage configuration | Uses shared local Ollama server | Windows user setting for shared Ollama server | Uses shared local Ollama server | Not available |
| Conversation history | Local plaintext SQLite | Local plaintext SQLite, separate product directory | Encrypted record payloads, per account | Not available |
| Basic text/CSV document context | Yes, bounded | Yes, bounded PDF/DOCX/XLSX/text support | Not implemented in current UI | Not available |
| Spreadsheet generation / preview | No | Yes, preview and user-approved save | Not implemented in current UI | Not available |
| Web search / weather | No | Optional Brave / Open-Meteo with per-session consent | Not in Secure app | Not available |
| Authentication / roles | No | No | Local password login and roles | Not available |
| Encrypted chat storage | No | No | AES-GCM payloads; SQLite metadata remains visible | Not available |
| Administrator controls | No | No | Local account provisioning, audit view, security/settings screens | Not available |
| Central administration / deployment profiles | No | No | No | Not implemented |
| EXE | Built; unsigned | Built; unsigned | Built; unsigned | Not built |
| Installer / uninstaller | Unsigned preview package | Unsigned preview package | Unsigned preview package | Not built |
| Model / Ollama bundled | No | No | No | No |

## Important edition boundaries

- **Free** is a limited, useful local chat app. Online tools and productivity
  features are not included in its package.
- **Professional** packages the existing full productivity workspace. It
  separates its chat, provider-cache, settings, and generated-file locations
  from the legacy `Zirak AI` folder.
- **Secure** is a separate early local workspace preview, not an overlay that
  imports Professional services. It does not yet include attachments,
  documents, spreadsheets, or secure backup/restore. Its navigation labels
  unavailable features explicitly; its model inventory only reads from local
  Ollama and does not download.
- **Enterprise** is not a product build. No central identity, policy
  distribution, deployment-profile, customer branding, or organization
  administration system exists. The feature registry intentionally marks it
  unavailable instead of representing Secure as Enterprise.

## Licensing and distribution

No final Free, Professional, Secure, or Enterprise agreement has been selected
or legally reviewed. There is no activation/entitlement system. Before
commercial distribution, obtain legal review of product terms, Qt/PySide
distribution obligations, Ollama/model licenses, online-provider terms, and
the business entity/publisher details. See [LICENSING_GUIDE.md](./LICENSING_GUIDE.md).

## Validation completed

The current test suite verifies policy registry validation, Free/Professional
online-service separation, product data-directory separation, Secure
authentication/storage, and existing consumer behavior. Preview installers
are separate NSIS packages, and install/uninstall was smoke-tested with data
preservation. Clean-machine and target-organization testing remain release
gates. A passing test suite does not establish commercial release readiness
or security certification.
