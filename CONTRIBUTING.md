# Contributing to SubtitleGuard

Thanks for considering a contribution.

## Before opening an issue

- Search existing issues to avoid duplicates.
- Use a minimal SRT sample that reproduces the problem.
- Remove personal, confidential or copyrighted content from examples.

## Development setup

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Pull requests

- Explain the problem and proposed change.
- Include tests for bug fixes and new validation behavior.
- Keep changes focused.
- Do not commit virtual environments, credentials or private media.
