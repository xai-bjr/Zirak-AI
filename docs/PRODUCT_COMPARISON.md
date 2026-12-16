# Zirak AI Editions — Current Checkout

**Status:** Engineering preview, reviewed 2026-12-16. Capabilities below refer
to source in this repository, not a commercial availability promise.

| Edition | Source in checkout | Current boundary |
|---|---|---|
| Free | Yes | Windows PySide6 chat app, local Ollama, model download, basic text/CSV context, local plaintext history. EXE build script exists; output is unsigned. |
| Secure | Yes | Separate early app with local accounts, roles, encrypted payloads, and fixed loopback Ollama policy. Its EXE build inputs are missing from this checkout. |
| Professional | Incomplete | Build script references launcher and requirements files that are not present. |
| Enterprise | No | No application or central administration system. |

## Security and privacy boundaries

Free does not encrypt conversation history. Secure's AES-GCM payload encryption
and DPAPI key protection are useful controls, but do not make the app
OS-isolated, certified, or suitable for sensitive workloads. Secure has no
automated backup/recovery. Neither edition bundles Ollama or model weights.

See the [privacy notice](PRIVACY_POLICY.md), [terms draft](TERMS_OF_USE.md),
and [installation guide](INSTALLATION_GUIDE.md) before trying a preview.
There is no signed public installer established by this checkout.
