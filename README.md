# SubtitleGuard

SubtitleGuard is a local-first subtitle quality assurance tool for SubRip (`.srt`) files. It checks subtitle structure, timing, reading speed, line layout and Unicode text.

## Features

* SRT parsing with UTF-8 and UTF-8 BOM support.
* Detect malformed timestamps, empty cues and invalid durations.
* Detect cue overlaps, out-of-order cues and duplicate cue numbers.
* Warn about high reading speed, long gaps and line-layout issues.
* Optionally compare subtitle timestamps with a supplied media duration.
* Export JSON and CSV reports.
* Malayalam and other Unicode text support.

## Requirements

* Python 3.10+
* Windows, macOS or Linux

## Windows installation

```powershell
git clone https://github.com/ajalkuttan/SubtitleGuard.git
cd SubtitleGuard
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal and activate again.

## Run tests

```powershell
python -m unittest discover -s tests -v
```

## Validation notes

Reading-speed and line-layout thresholds are configurable heuristics, not universal subtitle standards. Review warnings in context, especially for Malayalam and other scripts where word and character segmentation differ. The media-duration check uses a duration entered by the user; automatic media probing is not included yet.

## Privacy

SubtitleGuard processes uploaded subtitle content within the running application and does not send it to an external subtitle-processing service. When using a remotely hosted instance, uploaded files are transmitted to that hosting server for processing.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please include minimal, non-sensitive SRT examples with bug reports.

## License

MIT. See [LICENSE](LICENSE).
