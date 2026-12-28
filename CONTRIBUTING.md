# Contributing

Contributions to SubtitleGuard are welcome.

## Development setup

1. Fork the repository and clone your fork.
2. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

## Making changes

1. Create a focused branch for your change.
2. Keep changes small and clearly scoped.
3. Add or update automated tests for changed behaviour.
4. Preserve UTF-8 support, including Malayalam subtitle text.
5. Do not introduce external subtitle-processing services without discussion.

## Running tests

Run the test suite:

```powershell
python -m unittest discover -s tests -v
```

All tests should pass before submitting a pull request.

## Pull requests

Include:
- A clear description of the change.
- The problem being addressed.
- Test results.
- Screenshots for relevant interface changes.

## Privacy and sample files

Do not submit private subtitle files, credentials, personal information or copyrighted media samples. Use minimal synthetic examples for testing.