# Zirak AI Privacy and Data-Flow Notice (Engineering Preview)

This technical notice describes the current applications. It is not a final
legal privacy policy. Before external distribution, the product owner must
provide a legal publisher identity, contact, retention decisions, and
jurisdiction-specific legal review.

## Free

- Chat history is saved as plaintext in a local SQLite database under
  `%LOCALAPPDATA%\Zirak AI Free`.
- Prompts and any attached TXT/MD/CSV excerpt go to Ollama at the fixed
  loopback address `127.0.0.1:11434`.
- Free has no web search, weather service, telemetry, or cloud AI feature.
- The database is not encrypted. Other code running as the same Windows user
  may be able to read it.

## Professional and legacy consumer app

- Chats/settings are stored locally without encryption.
- Prompts/context are sent to the configured Ollama endpoint. If configured to
  a remote host, that host receives the request.
- Optional Brave search sends the explicit query; Open-Meteo weather sends
  the explicit location. The existing permission prompt does not attach
  documents or chat history to those provider requests.
- Search results/weather/cache history are stored locally.
- No application telemetry or hosted Zirak model endpoint was found in the
  inspected source.

## Secure

- The application requests Ollama only at `http://127.0.0.1:11434`, disables
  Qt proxy use, and disables HTTP redirects. It has no search, weather,
  browser, attachment, or cloud model client.
- Account and chat payloads are AES-GCM encrypted. The data key is protected
  by Windows DPAPI for the current Windows user.
- Opaque identifiers, timestamps, role/event metadata, and lockout counters
  remain visible in SQLite. The event chain is not externally anchored.
- There is no automated backup, recovery, telemetry, or remote update path.
- This does not control Windows Firewall, Ollama's own behavior, or other
  processes on the computer; it is not an OS-level air-gap.

## Enterprise

No Enterprise application is available.

## User controls and open work

The current applications offer local history management, but no common
cross-edition retention policy, encrypted backup/restore, subject-access
workflow, or organization-wide data deletion tool. No telemetry was observed
in the inspected source, but this statement is not a network certification.
Review the application version and provider settings before processing
confidential information.
