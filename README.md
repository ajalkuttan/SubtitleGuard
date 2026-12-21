# SubtitleGuard

**Subtitle quality assurance for SubRip (SRT) subtitle files.**

SubtitleGuard is a free, open-source tool that checks subtitle structure, timing, reading speed and basic synchronization against a supplied media duration. It supports Unicode subtitle text, including Malayalam.

## Features

- Parse and validate SRT subtitle files.
- Detect malformed or missing timestamps.
- Detect empty cues, non-positive durations, out-of-order cues and overlaps.
- Flag long gaps and high reading-speed cues.
- Optionally check subtitle timestamps against a manually entered media duration.
- Export JSON and CSV validation reports.
- Run locally using a Streamlit interface.

## Requirements

- Python 3.10 or newer.
- Windows, macOS or Linux.
- Internet connection for the initial dependency installation.

## Installation (Windows PowerShell)

```powershell
git clone https://github.com/YOUR-USERNAME/SubtitleGuard.git
cd SubtitleGuard

py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt

streamlit run app.py
```

If PowerShell blocks virtual-environment activation, use this command for the current terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Then open the local URL printed by Streamlit, usually `http://localhost:8501`.

## Run tests

```powershell
python -m unittest discover -s tests -v
```

## Usage

1. Start the app with `streamlit run app.py`.
2. Upload an `.srt` file.
3. Adjust the reading-speed and long-gap thresholds if required.
4. Optionally enter the audio/video duration in seconds.
5. Review errors and warnings.
6. Download the JSON or CSV report.

## Validation notes

Reading-speed checks are heuristic. Subtitle readability depends on language, line breaks, display size, audience and context. A warning is not automatically proof that a subtitle is incorrect.

The media-duration comparison uses a duration entered by the user; the first release does not automatically inspect audio or video files.

## Project status

This is the initial MVP. Contributions, bug reports and feature suggestions are welcome. Please include a small sample SRT file when reporting parsing bugs, and remove private or copyrighted material before sharing.

## Contributing

1. Fork the repository.
2. Create a branch for your change.
3. Add or update tests.
4. Run `python -m unittest discover -s tests -v`.
5. Open a pull request describing the change.

## Security

Do not commit private subtitle files, API keys, credentials or confidential media information. Report security issues privately to the repository maintainer rather than posting secrets in public issues.

## License

MIT. See [LICENSE](LICENSE).
