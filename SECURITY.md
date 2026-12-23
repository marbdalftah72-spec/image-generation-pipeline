<p align="center"><img src="assets/logo.svg" alt="Image Generation Pipeline logo" width="120"></p>

# Security policy

Image Generation Pipeline runs fully offline: no network calls, no API
keys, no third-party packages. The main surfaces to keep safe are
request validation (field limits in `validation.py`), file paths derived
from prompt slugs (`storage.py`), and JSON inputs accepted by the batch
command and the dict-in/dict-out API (`api.py`).

## Reporting a vulnerability

Please report privately through GitHub Security Advisories on this
repository (Security tab → "Report a vulnerability") instead of opening
a public issue. Include the request payload or command that reproduces
the problem and the Python version used.

## Supported versions

The latest release on the `main` branch is supported with security fixes.
