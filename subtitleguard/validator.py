"""Robust SubRip (SRT) parsing and quality validation."""

from __future__ import annotations

import re
from collections import Counter
from statistics import mean
from typing import Any

TIMESTAMP_RE = re.compile(
    r"^\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})(?:\s+.*)?$"
)
TAG_RE = re.compile(r"<[^>]*>")
WHITESPACE_RE = re.compile(r"\s+")


def timestamp_to_seconds(value: str) -> float:
    """Convert HH:MM:SS,mmm (or dot milliseconds) into seconds."""
    match = re.fullmatch(r"\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*", value)
    if not match:
        raise ValueError(f"Invalid timestamp: {value!r}")
    hours, minutes, seconds, fraction = match.groups()
    minutes_i, seconds_i = int(minutes), int(seconds)
    if minutes_i > 59 or seconds_i > 59:
        raise ValueError(f"Minutes and seconds must be between 00 and 59: {value!r}")
    return int(hours) * 3600 + minutes_i * 60 + seconds_i + int(fraction) / (10 ** len(fraction))


def seconds_to_timestamp(seconds: float) -> str:
    """Format seconds as HH:MM:SS,mmm."""
    total_ms = max(0, round(seconds * 1000))
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _issue(severity: str, cue: int | str, code: str, message: str) -> dict[str, Any]:
    return {"severity": severity, "cue": cue, "code": code, "message": message}


def parse_srt(content: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Parse SRT blocks while retaining recoverable cues and reporting malformed blocks."""
    normalized = content.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n[ \t]*\n", normalized.strip()) if normalized.strip() else []
    cues: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []

    for block_index, block in enumerate(blocks, start=1):
        lines = block.split("\n")
        first = lines[0].strip() if lines else ""
        if first.isdigit():
            cue_number: int | str = int(first)
            time_index = 1
        else:
            cue_number = block_index
            time_index = 0

        if time_index >= len(lines):
            issues.append(_issue("Error", cue_number, "MISSING_TIMESTAMP", "Cue has no timestamp line."))
            continue

        match = TIMESTAMP_RE.fullmatch(lines[time_index])
        if not match:
            issues.append(_issue("Error", cue_number, "INVALID_TIMESTAMP", "Timestamp line is missing or malformed."))
            continue

        g = match.groups()
        start_text = f"{g[0]}:{g[1]}:{g[2]},{g[3]}"
        end_text = f"{g[4]}:{g[5]}:{g[6]},{g[7]}"
        try:
            start, end = timestamp_to_seconds(start_text), timestamp_to_seconds(end_text)
        except ValueError as exc:
            issues.append(_issue("Error", cue_number, "INVALID_TIMESTAMP", str(exc)))
            continue

        text = "\n".join(lines[time_index + 1:]).strip()
        if not text:
            issues.append(_issue("Error", cue_number, "EMPTY_TEXT", "Subtitle cue has no text."))

        cues.append({
            "number": cue_number,
            "start": start,
            "end": end,
            "start_text": start_text,
            "end_text": end_text,
            "text": text,
        })

    if not blocks:
        issues.append(_issue("Error", "—", "EMPTY_FILE", "The file contains no subtitle cues."))
    return cues, issues


def validate_srt(
    content: str,
    cps_limit: float = 20.0,
    gap_limit: float = 5.0,
    media_duration: float | None = None,
    max_line_chars: int = 42,
    max_lines: int = 2,
) -> dict[str, Any]:
    """Validate structure, chronology, timing, reading speed and line layout.

    Character counts use Python Unicode code points after removing whitespace and
    markup tags. This is deterministic, but may differ from visible grapheme counts
    for scripts that use combining marks.
    """
    if cps_limit <= 0 or gap_limit < 0 or max_line_chars < 1 or max_lines < 1:
        raise ValueError("cps_limit and line limits must be positive; gap_limit may be zero.")
    if media_duration is not None and media_duration < 0:
        raise ValueError("media_duration cannot be negative.")

    cues, issues = parse_srt(content)
    numbers = [cue["number"] for cue in cues if isinstance(cue["number"], int)]
    for number, count in Counter(numbers).items():
        if count > 1:
            issues.append(_issue("Error", number, "DUPLICATE_CUE_NUMBER",
                                 f"Cue number {number} appears {count} times."))

    valid_durations: list[float] = []
    char_counts: list[int] = []
    cps_values: list[float] = []
    total_chars = 0

    for cue in cues:
        number, start, end = cue["number"], cue["start"], cue["end"]
        duration = end - start
        if duration <= 0:
            issues.append(_issue("Error", number, "NON_POSITIVE_DURATION",
                                 "Cue end time must be later than start time."))
            continue

        # Empty cues remain part of chronology checks, but do not contribute to
        # display-time or reading-speed statistics because they display no text.
        if not cue["text"]:
            if media_duration is not None and end > media_duration:
                issues.append(_issue("Error", number, "EXCEEDS_MEDIA_DURATION",
                                     f"Cue ends at {end:.3f}s, beyond media duration {media_duration:.3f}s."))
            continue

        valid_durations.append(duration)
        visible = TAG_RE.sub("", cue["text"])
        lines = [line.strip() for line in visible.splitlines()]
        chars = len(WHITESPACE_RE.sub("", visible))
        total_chars += chars
        char_counts.append(chars)
        cps = chars / duration
        cps_values.append(cps)

        if cps > cps_limit:
            issues.append(_issue("Warning", number, "HIGH_READING_SPEED",
                                 f"Reading speed is {cps:.1f} CPS (configured limit: {cps_limit:.1f})."))
        if len(lines) > max_lines:
            issues.append(_issue("Warning", number, "TOO_MANY_LINES",
                                 f"Cue has {len(lines)} lines; configured maximum is {max_lines}."))
        for line_index, line in enumerate(lines, start=1):
            line_length = len(WHITESPACE_RE.sub("", line))
            if line_length > max_line_chars:
                issues.append(_issue("Warning", number, "LINE_TOO_LONG",
                                     f"Line {line_index} has {line_length} non-whitespace characters "
                                     f"(configured maximum: {max_line_chars})."))
        if media_duration is not None and end > media_duration:
            issues.append(_issue("Error", number, "EXCEEDS_MEDIA_DURATION",
                                 f"Cue ends at {end:.3f}s, beyond media duration {media_duration:.3f}s."))

    # Compare each cue with the furthest-ending earlier cue in file order. This
    # catches nested overlaps that an adjacent-pair comparison can miss.
    furthest_end: float | None = None
    furthest_end_cue: int | str | None = None
    previous_start: float | None = None
    for cue in cues:
        start, end, number = cue["start"], cue["end"], cue["number"]
        if previous_start is not None and start < previous_start:
            issues.append(_issue("Error", number, "OUT_OF_ORDER",
                                 "Cue starts before the preceding cue in file order."))

        if furthest_end is not None:
            if start < furthest_end:
                issues.append(_issue("Error", number, "OVERLAP",
                                     f"Cue overlaps an earlier cue (cue {furthest_end_cue}) by "
                                     f"{furthest_end - start:.3f}s."))
            elif start - furthest_end > gap_limit:
                issues.append(_issue("Warning", number, "LONG_GAP",
                                     f"There is a {start - furthest_end:.2f}s gap before this cue."))

        if furthest_end is None or end > furthest_end:
            furthest_end = end
            furthest_end_cue = number
        previous_start = start

    if cues and cues[0]["start"] > gap_limit:
        issues.append(_issue("Warning", cues[0]["number"], "INITIAL_GAP",
                             f"First subtitle begins {cues[0]['start']:.2f}s after media start."))

    total_duration = sum(valid_durations)
    stats = {
        "cue_count": len(cues),
        "first_start": seconds_to_timestamp(cues[0]["start"]) if cues else None,
        "last_end": seconds_to_timestamp(max((cue["end"] for cue in cues), default=0)) if cues else None,
        "display_seconds": total_duration,
        "longest_cue_seconds": max(valid_durations, default=0.0),
        "average_chars": mean(char_counts) if char_counts else 0.0,
        "average_cps": total_chars / total_duration if total_duration > 0 else 0.0,
        "maximum_cps": max(cps_values, default=0.0),
    }
    return {"cues": cues, "issues": issues, "stats": stats}


def report_to_dict(result: dict[str, Any]) -> dict[str, Any]:
    """Return JSON-safe report data."""
    return {"stats": result["stats"], "issues": result["issues"]}
