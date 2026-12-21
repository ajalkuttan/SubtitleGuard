import io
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
    .metric-card { background:#111a2e; border:1px solid #263653; border-radius:14px;
                   padding:14px 16px; }
    .small-muted { color:#9aaac3; font-size:.9rem; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🛡️ SubtitleGuard</h1>
  <p>Subtitle quality assurance — validate timing, structure, readability and Unicode text.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Settings")
    cps_limit = st.number_input("Reading speed warning (characters/second)", min_value=5, max_value=50, value=20)
    gap_limit = st.number_input("Long gap warning (seconds)", min_value=1.0, max_value=30.0, value=5.0, step=0.5)
    st.caption("Files are processed locally by this app. No upload to a third-party service is performed.")

uploaded = st.file_uploader("Upload an SRT subtitle file", type=["srt"])
audio_duration = st.number_input(
    "Optional: audio/video duration in seconds",
    min_value=0.0, value=0.0, step=1.0,
    help="Enter the media duration manually. Leave 0 to skip the duration comparison."
)

if uploaded:
    raw = uploaded.getvalue()
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError:
            content = raw.decode("cp1252", errors="replace")
            st.warning("The file was not valid UTF-8. It was opened using a fallback encoding; check that special characters display correctly.")

    result = validate_srt(
        content,
        cps_limit=float(cps_limit),
        gap_limit=float(gap_limit),
        media_duration=float(audio_duration) if audio_duration > 0 else None,
    )

    stats = result["stats"]
    issues = result["issues"]
    errors = [x for x in issues if x["severity"] == "Error"]
    warnings = [x for x in issues if x["severity"] == "Warning"]
    passed = len(errors) == 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Subtitle cues", stats["cue_count"])
    c2.metric("Errors", len(errors))
    c3.metric("Warnings", len(warnings))
    c4.metric("Average reading speed", f'{stats["average_cps"]:.1f} CPS')

    if passed:
        st.success("No structural or timing errors were found.")
    else:
        st.error("Issues were found. Review the report before publishing.")

    st.subheader("Validation report")
    if issues:
        df = pd.DataFrame(issues)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No issues detected with the current settings.")

    st.subheader("Subtitle statistics")
    left, right = st.columns(2)
    with left:
        st.write(f'**First cue:** {stats["first_start"] or "—"}')
        st.write(f'**Last cue ends:** {stats["last_end"] or "—"}')
        st.write(f'**Total subtitle display time:** {stats["display_seconds"]:.2f} seconds')
    with right:
        st.write(f'**Longest cue:** {stats["longest_cue_seconds"]:.2f} seconds')
        st.write(f'**Average characters per cue:** {stats["average_chars"]:.1f}')
        st.write(f'**Maximum reading speed:** {stats["maximum_cps"]:.1f} CPS')

    report_json = json.dumps(report_to_dict(result), ensure_ascii=False, indent=2)
    st.download_button(
        "Download JSON report",
        data=report_json.encode("utf-8"),
        file_name=f"{Path(uploaded.name).stem}_subtitleguard_report.json",
        mime="application/json",
    )
    st.download_button(
        "Download issues as CSV",
        data=pd.DataFrame(issues, columns=["severity", "cue", "code", "message"]).to_csv(index=False).encode("utf-8"),
        file_name=f"{Path(uploaded.name).stem}_subtitleguard_issues.csv",
        mime="text/csv",
    )
else:
    st.info("Upload an .srt file to begin validation.")
    st.markdown("**Try the included sample:** open `samples/sample_malayalam.srt` from the project folder.")
