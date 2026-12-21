"""SRT parsing and quality checks for SubtitleGuard."""

from __future__ import annotations

import re
from statistics import mean
from typing import Any

TIMESTAMP_RE = re.compile(
    r"^\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})(?:\s+.*)?$"
)


def timestamp_to_seconds(value: str) -> float:
    """Convert HH:MM:SS,mmm or HH:MM:SS.mmm to seconds."""
    value = value.strip().replace(".", ",")
    match = re.fullmatch(r"(\d{1,2}):(\d{2}):(\d{2}),(\d{1,3})", value)
    if not match:
        raise ValueError(f"Invalid timestamp: {value}")
    hours, minutes, seconds, millis = map(int, match.groups())
    if minutes > 59 or seconds > 59:
        raise ValueError(f"Invalid timestamp: {value}")
    fraction = millis / (10 ** len(match.group(4)))
    return hours * 3600 + minutes * 60 + seconds + fraction


def seconds_to_timestamp(seconds: float) -> str:
    total_ms = max(0, round(seconds * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _issue(severity: str, cue: int | str, code: str, message: str) -> dict[str, Any]:
    return {"severity": severity, "cue": cue, "code": code, "message": message}


def parse_srt(content: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Parse SRT blocks, returning valid cues and parser issues."""
    normalized = content.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    blocks = re.split(r"\n[ \t]*\n", normalized.strip()) if normalized.strip() else []
    cues: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []

    for block_number, block in enumerate(blocks, start=1):
        lines = [line.rstrip() for line in block.split("\n")]
        if not lines:
            continue

        timestamp_index = 0
        cue_number: int | str = block_number
        if re.fullmatch(r"\d+", lines[0].strip()):
            cue_number = int(lines[0].strip())
            timestamp_index = 1

        if timestamp_index >= len(lines):
            issues.append(_issue("Error", cue_number, "MISSING_TIMESTAMP", "Cue has no timestamp line."))
            continue

        match = TIMESTAMP_RE.match(lines[timestamp_index])
        if not match:
            issues.append(_issue("Error", cue_number, "INVALID_TIMESTAMP", "Timestamp line is missing or malformed."))
            continue

        groups = match.groups()
        start_text = f"{groups[0]}:{groups[1]}:{groups[2]},{groups[3]}"
        end_text = f"{groups[4]}:{groups[5]}:{groups[6]},{groups[7]}"
        try:
            start = timestamp_to_seconds(start_text)
            end = timestamp_to_seconds(end_text)
        except ValueError as exc:
            issues.append(_issue("Error", cue_number, "INVALID_TIMESTAMP", str(exc)))
            continue

        text = "\n".join(lines[timestamp_index + 1:]).strip()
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

    return cues, issues


def validate_srt(
    content: str,
    cps_limit: float = 20.0,
    gap_limit: float = 5.0,
    media_duration: float | None = None,
) -> dict[str, Any]:
    """Validate SRT structure, timing and basic reading-speed heuristics."""
    cues, issues = parse_srt(content)
    cps_values: list[float] = []
    durations: list[float] = []
    character_counts: list[int] = []
    previous_start = None
    previous_end = None

    for cue in cues:
        number = cue["number"]
        start, end = cue["start"], cue["end"]
        duration = end - start
        visible_text = re.sub(r"<[^>]*>", "", cue["text"])
        char_count = len(re.sub(r"\s", "", visible_text))
        character_counts.append(char_count)

        if duration <= 0:
            issues.append(_issue("Error", number, "NON_POSITIVE_DURATION", "Cue end time must be later than start time."))
        else:
            durations.append(duration)
            cps = char_count / duration
            cps_values.append(cps)
            if cps > cps_limit:
                issues.append(_issue("Warning", number, "HIGH_READING_SPEED",
                                     f"Reading speed is {cps:.1f} characters/second (limit: {cps_limit:.1f})."))

        if previous_start is not None and start < previous_start:
            issues.append(_issue("Error", number, "OUT_OF_ORDER",
                                 "Cue starts before the previous cue; subtitle cues should be chronological."))

        if previous_end is not None:
            if start < previous_end:
                issues.append(_issue("Error", number, "OVERLAP",
                                     f"Cue overlaps the previous cue by {previous_end - start:.3f} seconds."))
            elif start - previous_end > gap_limit:
                issues.append(_issue("Warning", number, "LONG_GAP",
                                     f"There is a {start - previous_end:.2f}-second gap before this cue."))

        if media_duration is not None and end > media_duration:
            issues.append(_issue("Error", number, "EXCEEDS_MEDIA_DURATION",
                                 f"Cue ends at {end:.3f}s, beyond media duration {media_duration:.3f}s."))

        previous_start, previous_end = start, end

    if cues and cues[0]["start"] > gap_limit:
        issues.append(_issue("Warning", cues[0]["number"], "INITIAL_GAP",
                             f"First subtitle begins {cues[0]['start']:.2f} seconds after the media starts."))

    stats = {
        "cue_count": len(cues),
        "first_start": seconds_to_timestamp(cues[0]["start"]) if cues else None,
        "last_end": seconds_to_timestamp(cues[-1]["end"]) if cues else None,
        "display_seconds": sum(durations),
        "longest_cue_seconds": max(durations, default=0.0),
        "average_chars": mean(character_counts) if character_counts else 0.0,
        "average_cps": mean(cps_values) if cps_values else 0.0,
        "maximum_cps": max(cps_values, default=0.0),
    }

    if not cues and not issues:
        issues.append(_issue("Error", "—", "EMPTY_FILE", "The file contains no subtitle cues."))

    return {"cues": cues, "issues": issues, "stats": stats}


def report_to_dict(result: dict[str, Any]) -> dict[str, Any]:
    """Return a JSON-serializable report without duplicating cue text."""
    return {"stats": result["stats"], "issues": result["issues"]}
