import json
from pathlib import Path

import pandas as pd
import streamlit as st

from subtitleguard.validator import validate_srt, report_to_dict

st.set_page_config(page_title="SubtitleGuard", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
.stApp { background: #0b1020; }
[data-testid="stSidebar"] { background: #111a2e; }
.hero { padding: 1.5rem 1.7rem; border: 1px solid #263653; border-radius: 18px;
        background: linear-gradient(120deg,#14213d,#101827); margin-bottom: 1rem; }
.hero h1 { margin: 0; color: #f4f7ff; font-size: 2.2rem; }
.hero p { color: #aab8d0; margin: .45rem 0 0; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
<h1>🛡️ SubtitleGuard 2.0</h1>
<p>Subtitle quality assurance — structure, timing, readability and Unicode diagnostics.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Validation settings")
    cps_limit = st.number_input("Reading speed limit (CPS)", 5.0, 50.0, 20.0, 1.0)
    gap_limit = st.number_input("Long gap threshold (seconds)", 0.0, 30.0, 5.0, 0.5)
    max_line_chars = st.number_input("Maximum characters per line", 1, 100, 42)
    max_lines = st.number_input("Maximum lines per cue", 1, 5, 2)
    st.caption("Files are processed locally in this application.")

uploaded = st.file_uploader("Upload an SRT subtitle file", type=["srt"])
media_duration = st.number_input("Optional media duration (seconds)", min_value=0.0, value=0.0, step=1.0)

if uploaded:
    raw = uploaded.getvalue()
    try:
        content = raw.decode("utf-8-sig")
        encoding_note = "UTF-8"
    except UnicodeDecodeError:
        st.error("This file is not valid UTF-8. Convert it to UTF-8 and upload it again. No lossy fallback decoding was applied.")
        st.stop()

    result = validate_srt(
        content,
        cps_limit=float(cps_limit),
        gap_limit=float(gap_limit),
        media_duration=float(media_duration) if media_duration > 0 else None,
        max_line_chars=int(max_line_chars),
        max_lines=int(max_lines),
    )
    stats, issues = result["stats"], result["issues"]
    errors = [item for item in issues if item["severity"] == "Error"]
    warnings = [item for item in issues if item["severity"] == "Warning"]

    a, b, c, d = st.columns(4)
    a.metric("Subtitle cues", stats["cue_count"])
    b.metric("Errors", len(errors))
    c.metric("Warnings", len(warnings))
    d.metric("Average CPS", f'{stats["average_cps"]:.1f}')

    if errors:
        st.error("Validation found errors. Review the report before publishing.")
    elif warnings:
        st.warning("No structural errors found, but readability warnings need review.")
    else:
        st.success("No issues detected with the current validation settings.")

    st.subheader("Validation report")
    if issues:
        st.dataframe(pd.DataFrame(issues), use_container_width=True, hide_index=True)
    else:
        st.info("No issues detected.")

    st.subheader("Subtitle statistics")
    left, right = st.columns(2)
    left.write(f'**First cue:** {stats["first_start"] or "—"}')
    left.write(f'**Last cue ends:** {stats["last_end"] or "—"}')
    left.write(f'**Total display time:** {stats["display_seconds"]:.2f} seconds')
    right.write(f'**Longest cue:** {stats["longest_cue_seconds"]:.2f} seconds')
    right.write(f'**Average characters per cue:** {stats["average_chars"]:.1f}')
    right.write(f'**Maximum CPS:** {stats["maximum_cps"]:.1f}')
    st.caption(f"Detected text encoding: {encoding_note}")

    stem = Path(uploaded.name).stem
    st.download_button("Download JSON report",
        data=json.dumps(report_to_dict(result), ensure_ascii=False, indent=2).encode("utf-8"),
        file_name=f"{stem}_subtitleguard_report.json", mime="application/json")
    csv_data = pd.DataFrame(issues, columns=["severity", "cue", "code", "message"]).to_csv(index=False).encode("utf-8-sig")
    st.download_button("Download issues as CSV", data=csv_data,
        file_name=f"{stem}_subtitleguard_issues.csv", mime="text/csv")
else:
    st.info("Upload an .srt file to begin validation.")
    st.caption("Sample file: samples/sample_malayalam.srt")
