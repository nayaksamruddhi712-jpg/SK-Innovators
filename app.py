"""
Streamlit Web Interface - Multi-Agent AI Resume Screening System
----------------------------------------------------------------
Provides a clean dashboard powered by the existing backend modules:
  - resume_parser.py
  - ranking_agent.py
  - report_agent.py
  - main.py

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import contextlib
import io
import os
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

import main as pipeline_main
from claude_batch_agent import (
    DEFAULT_CLAUDE_MODEL,
    evaluate_resumes_with_claude_batch,
    is_claude_configured,
)
from ranking_agent import rank_candidates
from report_agent import save_json_report, save_markdown_report
from resume_parser import parse_resumes


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_JD_PATH = BASE_DIR / "job_description.txt"
LOCAL_RESUMES_DIR = BASE_DIR / "resumes"
LOCAL_REPORTS_DIR = BASE_DIR / "reports"


def _load_default_jd_text() -> str:
    """Load default job description text from `job_description.txt` if available."""
    if DEFAULT_JD_PATH.exists():
        return DEFAULT_JD_PATH.read_text(encoding="utf-8")
    return (
        "Role: Python Backend Developer\n\n"
        "Required Skills:\n"
        "Python, FastAPI or Django, SQL, Git, REST APIs\n\n"
        "Preferred Skills:\n"
        "PostgreSQL, Docker, AWS, Pytest, Redis, CI/CD, Linux\n"
    )


def _format_list(items: list[str], empty_label: str = "None") -> str:
    """Format a list of strings cleanly for table/card display."""
    return ", ".join(items) if items else empty_label


def _run_screening_for_inputs(
    uploaded_files: list,
    jd_text: str,
    include_local_resumes: bool,
    enable_claude_batch: bool = False,
    anthropic_api_key: str | None = None,
    claude_model: str = DEFAULT_CLAUDE_MODEL,
) -> dict:
    """
    Save uploaded PDFs (and optionally copy local resumes) into a temporary
    workspace, then run the existing resume_parser, ranking_agent, optional
    claude_batch_agent, and report_agent modules without modifying disk files.
    """
    with tempfile.TemporaryDirectory() as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        resumes_dir = tmp_dir / "resumes"
        reports_dir = tmp_dir / "reports"
        jd_path = tmp_dir / "job_description.txt"

        resumes_dir.mkdir(parents=True, exist_ok=True)
        jd_path.write_text(jd_text, encoding="utf-8")

        # Write uploaded PDFs into the temporary resumes folder
        for uploaded_file in uploaded_files:
            safe_name = Path(uploaded_file.name).name
            target_path = resumes_dir / safe_name
            target_path.write_bytes(uploaded_file.getvalue())

        # Optionally include existing PDFs from local resumes/ without overwriting uploads
        if include_local_resumes and LOCAL_RESUMES_DIR.exists():
            for pdf_file in sorted(LOCAL_RESUMES_DIR.glob("*.pdf")):
                dest_path = resumes_dir / pdf_file.name
                if not dest_path.exists():
                    dest_path.write_bytes(pdf_file.read_bytes())

        parsed_resumes = parse_resumes(resumes_dir)
        job_desc, ranked_candidates = rank_candidates(parsed_resumes, jd_path)

        batch_metadata = {"enabled": False, "status": "skipped", "reason": "Disabled in UI."}
        if enable_claude_batch:
            ranked_candidates, batch_metadata = evaluate_resumes_with_claude_batch(
                parsed_resumes=parsed_resumes,
                ranked_candidates=ranked_candidates,
                job_desc=job_desc,
                api_key=anthropic_api_key,
                model=claude_model,
            )

        md_path = save_markdown_report(
            job_desc, ranked_candidates, reports_dir / "evaluation_report.md"
        )
        json_path = save_json_report(
            job_desc,
            ranked_candidates,
            reports_dir / "evaluation_report.json",
            batch_metadata=batch_metadata,
        )

        return {
            "job_desc": job_desc,
            "parsed_resumes": parsed_resumes,
            "ranked_candidates": ranked_candidates,
            "batch_metadata": batch_metadata,
            "md_report": md_path.read_text(encoding="utf-8"),
            "json_report": json_path.read_text(encoding="utf-8"),
        }


def _run_default_main_pipeline() -> dict:
    """
    Execute `main.main()` directly on the local `resumes/` and `job_description.txt`
    files and load the generated Markdown/JSON reports for display.
    """
    stdout_buffer = io.StringIO()
    with contextlib.redirect_stdout(stdout_buffer):
        pipeline_main.main()

    parsed_resumes = parse_resumes(LOCAL_RESUMES_DIR)
    job_desc, ranked_candidates = rank_candidates(parsed_resumes, DEFAULT_JD_PATH)

    md_file = LOCAL_REPORTS_DIR / "evaluation_report.md"
    json_file = LOCAL_REPORTS_DIR / "evaluation_report.json"

    return {
        "job_desc": job_desc,
        "parsed_resumes": parsed_resumes,
        "ranked_candidates": ranked_candidates,
        "md_report": md_file.read_text(encoding="utf-8") if md_file.exists() else "",
        "json_report": json_file.read_text(encoding="utf-8") if json_file.exists() else "",
        "console_log": stdout_buffer.getvalue(),
    }


def _render_results(results: dict) -> None:
    """Render summary metrics, ranking table, downloads, and candidate details."""
    job_desc = results["job_desc"]
    ranked_candidates = results["ranked_candidates"]

    if not ranked_candidates:
        st.warning("No PDF resumes were found to evaluate.")
        return

    st.divider()
    st.subheader(f"Screening Results — {job_desc['role']}")

    # Parsed job requirements summary
    req_skills_str = (
        ", ".join(" or ".join(g) for g in job_desc["required_skills"]) or "None"
    )
    pref_skills_str = (
        ", ".join(" or ".join(g) for g in job_desc["preferred_skills"]) or "None"
    )
    min_exp = job_desc["min_years_experience"]
    min_exp_str = f"{min_exp:.1f} year(s)" if min_exp is not None else "Not specified"

    st.info(
        f"**Required Skills:** {req_skills_str}  \n"
        f"**Preferred Skills:** {pref_skills_str}  \n"
        f"**Minimum Experience:** {min_exp_str}"
    )

    batch_meta = results.get("batch_metadata") or {}
    if batch_meta.get("status") == "completed":
        st.success(
            f"Claude Message Batch `{batch_meta.get('batch_id')}` completed "
            f"({batch_meta.get('requests_submitted', 0)} resume(s) using `{batch_meta.get('model')}`)."
        )
    elif batch_meta.get("enabled") and batch_meta.get("status") in {"error", "timeout", "skipped"}:
        st.warning(batch_meta.get("reason", "Claude batch evaluation was skipped."))

    # Top-level KPI metrics
    total_count = len(ranked_candidates)
    strong_count = sum(
        1 for c in ranked_candidates if "Strong" in c["recommendation"]
    )
    partial_count = sum(
        1 for c in ranked_candidates if "Partial" in c["recommendation"]
    )
    top_score = max(c["score"] for c in ranked_candidates)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Candidates Screened", total_count)
    col2.metric("Strong Matches", strong_count)
    col3.metric("Partial Matches", partial_count)
    col4.metric("Highest Match Score", f"{top_score:.1f}%")

    # Candidate Ranking Table
    st.markdown("### Candidate Ranking Table")
    table_rows = []
    for item in ranked_candidates:
        table_rows.append(
            {
                "Rank": f"#{item['rank']}",
                "Candidate": item["candidate_name"],
                "File": item["file_name"],
                "Match Score (%)": item["score"],
                "Matched Skills": _format_list(item["matched_skills"]),
                "Missing Required Skills": _format_list(item["missing_required_skills"]),
                "Missing Fields": _format_list(item["missing_fields"]),
                "Recommendation": item["recommendation"],
            }
        )

    df = pd.DataFrame(table_rows)
    st.dataframe(df, width="stretch", hide_index=True)

    # Downloadable Reports
    st.markdown("### Download Evaluation Reports")
    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        st.download_button(
            label="Download Markdown Report (.md)",
            data=results["md_report"],
            file_name="evaluation_report.md",
            mime="text/markdown",
            width="stretch",
        )
    with dl_col2:
        st.download_button(
            label="Download JSON Report (.json)",
            data=results["json_report"],
            file_name="evaluation_report.json",
            mime="application/json",
            width="stretch",
        )

    with st.expander("Preview Generated Reports (Markdown & JSON)"):
        tab_md, tab_json = st.tabs(["Markdown Report", "JSON Report"])
        with tab_md:
            st.markdown(results["md_report"])
        with tab_json:
            st.code(results["json_report"], language="json")

    # Detailed Candidate Breakdown
    st.markdown("### Detailed Candidate Breakdown")
    for item in ranked_candidates:
        header = (
            f"#{item['rank']} — {item['candidate_name']} "
            f"({item['score']:.1f}%) | {item['recommendation']}"
        )
        with st.expander(header, expanded=(item["rank"] <= 3)):
            st.progress(min(1.0, max(0.0, item["score"] / 100.0)))

            info_col, skills_col = st.columns(2)
            with info_col:
                st.write(f"**File Name:** `{item['file_name']}`")
                st.write(f"**Email:** {item['email'] or 'MISSING'}")
                st.write(f"**Phone:** {item['phone'] or 'MISSING'}")
                st.write(
                    f"**Relevant Experience:** {item['relevant_years_experience']:.1f} year(s)"
                )
                st.write(f"**Missing Fields:** {_format_list(item['missing_fields'])}")

            with skills_col:
                st.write(
                    f"**Matched Required Skills:** "
                    f"{_format_list(item['matched_required_skills'])}"
                )
                st.write(
                    f"**Missing Required Skills:** "
                    f"{_format_list(item['missing_required_skills'])}"
                )
                st.write(
                    f"**Matched Preferred Skills:** "
                    f"{_format_list(item['matched_preferred_skills'])}"
                )
                st.write(f"**All Matched Skills:** {_format_list(item['matched_skills'])}")
                st.write(f"**Recommendation:** {item['recommendation']}")

            ai_eval = item.get("ai_evaluation")
            if ai_eval:
                st.markdown("---")
                st.markdown(f"**Claude AI Evaluation ({ai_eval.get('model', 'Claude')})**")
                if ai_eval.get("summary"):
                    st.write(ai_eval["summary"])
                if ai_eval.get("strengths"):
                    st.write(f"**AI Strengths:** {'; '.join(ai_eval['strengths'])}")
                if ai_eval.get("gaps"):
                    st.write(f"**AI Gaps:** {'; '.join(ai_eval['gaps'])}")
                if ai_eval.get("interview_questions"):
                    st.write("**Suggested Interview Questions:**")
                    for q in ai_eval["interview_questions"]:
                        st.write(f"- {q}")


def main() -> None:
    """Render the Streamlit AI Resume Screening Dashboard."""
    st.set_page_config(
        page_title="AI Resume Screening System",
        page_icon="📄",
        layout="wide",
    )

    st.title("AI Resume Screening System")
    st.caption(
        "Multi-Agent Resume Screening Dashboard powered by `resume_parser.py`, "
        "`ranking_agent.py`, `report_agent.py`, and `main.py`."
    )

    # Sidebar controls & pipeline info
    with st.sidebar:
        st.header("Pipeline Controls")
        st.markdown(
            "**Active Agents:**\n"
            "1. **Resume Parser** (`resume_parser.py`)\n"
            "2. **Ranking Agent** (`ranking_agent.py`)\n"
            "3. **Claude Batch Agent** (`claude_batch_agent.py`)\n"
            "4. **Report Agent** (`report_agent.py`)"
        )

        local_pdf_count = (
            len(list(LOCAL_RESUMES_DIR.glob("*.pdf")))
            if LOCAL_RESUMES_DIR.exists()
            else 0
        )
        include_local = st.checkbox(
            f"Include local `resumes/` PDFs ({local_pdf_count} found)",
            value=False,
            help="Combine uploaded PDFs with existing files in the local resumes/ folder.",
        )

        st.divider()
        st.markdown("**Anthropic Claude Batch AI**")
        env_key_present = bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())
        enable_claude = st.checkbox(
            "Enable Claude Batch Evaluation",
            value=env_key_present,
            help="Uses Anthropic's Message Batches API to add AI summaries and interview questions.",
        )
        api_key_input = st.text_input(
            "Anthropic API Key (optional if set in env)",
            type="password",
            help="Leave blank if ANTHROPIC_API_KEY is already set in your environment.",
        )
        claude_model = st.selectbox(
            "Claude Model",
            options=["claude-haiku-5-5", "claude-opus-5-5", "claude-sonnet-4-5", "claude-haiku-4-5"],
            index=0,
        )
        if enable_claude and not is_claude_configured(api_key_input or None):
            st.caption("Set `ANTHROPIC_API_KEY` or paste a key above to run batch AI review.")

        st.divider()
        st.markdown("**Quick Local Run**")
        if st.button("Run `main.py` on Local Folder", width="stretch"):
            with st.spinner("Running main.py pipeline..."):
                st.session_state["screening_results"] = _run_default_main_pipeline()
                st.session_state["jd_text_input"] = _load_default_jd_text()

    # Main input layout
    input_col1, input_col2 = st.columns([1.2, 1])

    if "jd_text_input" not in st.session_state:
        st.session_state["jd_text_input"] = _load_default_jd_text()

    with input_col1:
        jd_text = st.text_area(
            "Job Description",
            height=260,
            key="jd_text_input",
            help=(
                "Edit Role, Required Skills, Preferred Skills, or Minimum Experience. "
                "Candidates are ranked dynamically against this text."
            ),
        )

    with input_col2:
        uploaded_files = st.file_uploader(
            "Upload PDF Resumes",
            type=["pdf"],
            accept_multiple_files=True,
            help="Upload one or more candidate resume PDFs to screen.",
        )
        if uploaded_files:
            st.success(f"{len(uploaded_files)} PDF file(s) ready for screening.")
            with st.expander("Uploaded Files"):
                for f in uploaded_files:
                    st.write(f"- `{f.name}` ({f.size:,} bytes)")
        else:
            st.info(
                "Upload PDF resumes above, or enable **Include local `resumes/` PDFs** "
                "in the sidebar to test with existing resumes."
            )

    if st.button("Screen Resumes", type="primary", width="stretch"):
        if not jd_text.strip():
            st.warning("Please enter a job description before screening resumes.")
        elif not uploaded_files and not include_local:
            st.warning(
                "Please upload at least one PDF resume (or check 'Include local `resumes/` PDFs' in the sidebar)."
            )
        else:
            with st.spinner("Parsing PDFs, ranking candidates, and generating reports..."):
                st.session_state["screening_results"] = _run_screening_for_inputs(
                    uploaded_files=uploaded_files or [],
                    jd_text=jd_text,
                    include_local_resumes=include_local,
                    enable_claude_batch=enable_claude,
                    anthropic_api_key=api_key_input.strip() or None,
                    claude_model=claude_model,
                )

    if "screening_results" in st.session_state:
        _render_results(st.session_state["screening_results"])


if __name__ == "__main__":
    main()
