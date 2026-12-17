# Zirak AI Privacy and Data-Flow Notice

**Status:** Engineering-preview disclosure, last reviewed 2026-12-17. This is
not legal advice or a jurisdiction-specific privacy policy. Before public
commercial release, the publisher must verify these data flows, choose a
retention/contact process, and obtain appropriate legal review.

## Desktop applications

### Free Edition

- Conversation history is stored as plaintext in a local SQLite database
  under `%LOCALAPPDATA%\Zirak AI Free`.
- Prompts and selected TXT/MD/CSV context are sent to Ollama at the configured
  endpoint. The default endpoint is `127.0.0.1:11434`; a local endpoint does
  not encrypt chat history stored on disk.
- Downloading a model contacts Ollama's configured model registry and uses
  network bandwidth and disk space.
- No Zirak-hosted AI endpoint or application telemetry is part of the Free
  source inspected for this notice. This is not a network certification.

### Professional Edition public source preview

- The current source preview uses Ollama only at
  `http://127.0.0.1:11434`; it does not include a configurable remote endpoint
  or third-party search/weather client.
- Prompts and selected document excerpts are sent to that local Ollama service
  when the user submits a prompt.
- The Model Management view reads installed model names and reported file
  sizes from Ollama's local `/api/tags` endpoint. The app reads total system
  memory locally to offer rough model-fit guidance; it does not transmit this
  hardware information to Zirak AI.
- Model downloads use Ollama's configured registry and storage and require
  internet bandwidth and local disk space. Custom `OLLAMA_MODELS` locations
  remain controlled by the Ollama server; Zirak AI does not scan or move them.
- Chat history is stored as plaintext in a separate SQLite database under
  `%LOCALAPPDATA%\Zirak AI Professional`.
- App locking, inactivity locking, and chat-history encryption are not
  implemented in this preview. The UI discloses this limitation.
- PDF/DOCX/XLSX/TXT/MD/CSV text extraction is bounded to 1.5 MB input files
  and up to 24,000 extracted characters. The UI previews a portion and asks
  for confirmation before attaching text.
- The source and build manifest are present in this checkout. Any separately
  distributed binary must be checked against its exact source/build.

### Secure Edition

- The inspected Secure client permits Ollama only at
  `http://127.0.0.1:11434`, disables Qt proxy use, and disables HTTP redirects.
- Account and chat payloads are AES-GCM encrypted in SQLite. The data key is
  protected using Windows DPAPI for the current Windows user; loss of that
  profile/key can make data unrecoverable.
- Opaque identifiers, timestamps, role/event metadata, and lockout counters
  remain visible in SQLite. The event chain is not externally anchored.
- Secure has no search, weather, browser, attachment, or cloud model client in
  the inspected source. This does not control Windows, Ollama, other processes,
  or network activity outside the application. It is not an OS-level air gap
  or security certification.

## Website

The static `index.html` website loads Google Fonts and the Three.js library
from jsDelivr. A browser connecting to those providers exposes normal
connection metadata such as IP address and user-agent to them. The page has no
first-party analytics, advertising, or submission form in the inspected
version. The website host may keep its own access logs; consult that host's
privacy notice.

## Choices and data deletion

The first-launch creator welcome is shown once per app profile and its
dismissed state is stored in the user's local application settings. It does
not collect a name or send information to Zirak AI.

Chat data remains on the computer unless a user selects a remote Ollama
endpoint or invokes an optional online feature in an edition that provides
one. Users should avoid entering sensitive information into an unassessed
preview. To remove local data, close the app and deliberately delete that
edition's data directory under `%LOCALAPPDATA%`; this is permanent and may
remove settings as well as history.

No common retention schedule, encrypted backup/restore, or account-level
privacy request workflow is implemented. Third-party model and service
providers have their own terms and privacy practices.
