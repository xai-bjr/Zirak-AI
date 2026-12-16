# Sharing and Distributing Zirak AI

## What is safe to share right now?

Free, Professional, and Secure have separate unsigned engineering-preview
executables and Setup packages. They are not commercial or
security-certified products. A private Git repository is the safest way to
share the source with named collaborators. Add only the GitHub users or teams
that the project owner intends to authorize. Do not put an access token,
password, private key, Ollama model, or user database in Git.

The three editions install separately; none bundles Ollama or an LLM model.
Each recipient must install Ollama and download a compatible model on their
own computer. Keep these previews internal until they have passed clean-
machine testing and the appropriate legal, licensing, and security reviews.

## Private GitHub repository

1. The repository owner creates a **private** repository in their personal
   account or organization.
2. Push only the project's Git history. Check `git status` and review every
   staged file before committing or pushing.
3. In GitHub repository **Settings → Collaborators and teams**, invite the
   specific people or organization teams who should have access. Grant the
   minimum role they need. Do not use a public repository for permissioned
   access.
4. Require multifactor authentication, protect the default branch, and use
   reviewed pull requests for changes if the organization supports those
   controls.
5. Remove access promptly when a person no longer needs it. A private
   repository does not prevent an authorized collaborator from copying files.

This checkout has no GitHub remote, accessible GitHub CLI login, or
repository-owner identity configured. Publishing must be completed from an
authorized GitHub account after the owner has created or selected the
destination repository.

## Clean source bundle

Use the tracked project source and documentation, not the whole working
directory. Exclude:

- `.venv`, `.venv-secure`, other virtual environments, caches, `build/`, and
  `dist/`;
- `models/`, model weights, `OllamaSetup.exe`, and any downloaded executables;
- `backups/`, SQLite databases, chat histories, settings, local logs, and
  diagnostic reports such as `_env_check.py` output;
- `.env` files, API keys, signing certificates, private keys, and credentials.

The root `.gitignore` excludes these common assets. Always inspect the staged
file list before pushing, because ignore rules do not untrack files already
committed in a pre-existing repository.

To create a clean source archive, run `.\package_source.ps1`. It writes
`dist\release\ZirakAI-Source.zip` from an explicit source/documentation
allowlist.

Build all three EXEs and preview installers, then run `.\package_pilot.ps1` to
create `dist\release\ZirakAI-All-Editions-Preview-Windows.zip` with the
executables, installers, source archive, and documentation. SHA-256 hashes
for every binary, the source archive, and the bundle are written to
`dist\release\SHA256SUMS.txt`.

The `.github/workflows/secure-windows.yml` workflow runs the test suite and
builds the three unsigned executables on Windows for pushes, pull requests, or
manual runs. GitHub Actions retains the build artifact for 14 days; it does
not produce installers or a signed production release.

## Building and trying the Windows executable

On a Windows build machine with Python 3.11+:

```powershell
py -m venv .venv-secure
.\.venv-secure\Scripts\python.exe -m pip install -r secure_build_requirements.txt
.\build_secure_exe.ps1
```

Test `dist\secure\ZirakAI-Secure.exe` on a clean Windows account or machine,
with Ollama installed and a model available. The first run creates the
Secure Edition administrator and Windows-user-bound DPAPI key. Do not copy
that profile's database/key pair as a way to provision another person; each
recipient must create their own local setup.

The executable is not signed. Windows SmartScreen or endpoint protection may
warn about it. Distribute checksums over a trusted channel, and do not tell
recipients to bypass security warnings. A proper public or organizational
release still needs code signing, a reviewed installer/update path, SBOM,
third-party notices, backup/recovery design, and independent security
assessment.

## Legal and security gates

- Keep the repository private until the owner chooses and reviews a license.
  Do not assume a default open-source license.
- Review Ollama and every model's license and redistribution terms. This
  executable does not bundle either.
- Review licenses/attribution for Python dependencies and optional online
  service providers before distributing the consumer edition.
- The consumer edition stores chats/settings without encryption. Do not
  represent it as Secure Edition or recommend it for confidential data.
- The Secure Edition is not certified, air-gapped, or a substitute for an
  organization's endpoint, firewall, identity, retention, or compliance
  controls.
