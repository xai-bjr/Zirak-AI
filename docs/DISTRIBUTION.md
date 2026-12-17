# Sharing and Distributing Zirak AI

## Current status

Free and Professional have Windows executable build scripts; Professional is
now available as public source. The Professional Windows executable has not
been verified. Any outputs are unsigned engineering-preview software, not
commercial or security-certified releases. Secure's build script still references missing
launcher/requirements files. Enterprise is not implemented. See the
[installation guide](INSTALLATION_GUIDE.md).

Do not distribute credentials, API keys, signing keys, databases, chat
histories, model weights, local logs, or personal data. The root `.gitignore`
excludes common generated material, but already tracked files remain tracked;
inspect the complete file list before making a source archive.

## Free preview build

On Windows with Python 3.11:

```powershell
.\build_free_exe.ps1
```

The executable is written to `dist\free\ZirakAI-Free.exe`. It does not bundle
Ollama or models. Review third-party terms before redistributing any
dependency, installer, model, or provider integration. Do not instruct users
to bypass Windows security warnings for unsigned software.

For the Professional source preview, follow the Python launch commands in the
[installation guide](INSTALLATION_GUIDE.md). To attempt an executable build,
run `.\build_professional_exe.ps1`; it should write
`dist\professional\ZirakAI-Professional.exe`, but the build has not yet been
verified in this Linux workspace. Professional currently provides local
Ollama chat and bounded document context, not web search, weather,
spreadsheet-generation, payment, or licensing services.

The NSIS templates and all-editions packaging script are not a complete
release pipeline in this checkout. A production release still needs signed
artifacts, clean-machine installation testing, a verified update path, an
SBOM, dependency/asset notices, and appropriate legal and security review.

## License and user data

The repository includes an MIT License for covered source code. That license
does not supply a product EULA, make the preview safe, or grant rights to
Ollama, model weights, fonts, or third-party services. The [terms draft](TERMS_OF_USE.md)
and [licensing notes](LICENSING_GUIDE.md) explain the distinction.

Free history is plaintext under `%LOCALAPPDATA%\Zirak AI Free`. Keep user data
out of source archives and request consent before handling a user's database.
