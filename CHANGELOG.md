# Changelog

## 2.0.0 - Validation engine redevelopment

- Improved SRT parsing and timestamp validation.
- Added duplicate cue-number, line-length and line-count diagnostics.
- Corrected average CPS to use total characters divided by total display duration.
- Removed lossy CP1252 fallback; invalid UTF-8 is now reported clearly.
- Expanded automated regression coverage.
- Added configurable reading-speed, gap, maximum line-length and maximum line-count thresholds.
- Added GitHub Actions CI to run automated tests on Python 3.10, 3.11 and 3.12.
