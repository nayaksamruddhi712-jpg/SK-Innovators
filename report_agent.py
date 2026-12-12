"""
Report Agent Module
-------------------
Generates a clear, consistent candidate evaluation report in both:
  1. Console output (formatted summary table + per-candidate breakdown)
  2. Saved report files under `reports/evaluation_report.md` and
     `reports/evaluation_report.json`
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path


def _format_list(items: list[str], empty_label: str = "None") -> str:
    """Format a list of strings cleanly for display."""
    return ", ".join(items) if items else empty_label


def _format_min_experience(min_years: float | None) -> str:
    """Display minimum experience only when explicitly defined in job_description.txt."""
    if min_years is None:
        return "Not specified"
    return f"{min_years:.1f} year(s)"


def print_console_report(job_desc: dict, ranked_candidates: list[dict]) -> None:
    """Print the ranked candidate evaluation report to the console."""
    separator = "=" * 92
    sub_separator = "-" * 92

    required_display = ", ".join(" or ".join(g) for g in job_desc["required_skills"]) or "None"
    preferred_display = ", ".join(" or ".join(g) for g in job_desc["preferred_skills"]) or "None"
    min_exp_display = _format_min_experience(job_desc["min_years_experience"])

    print(separator)
    print(f"AI RESUME SCREENING REPORT - ROLE: {job_desc['role'].upper()}")
    print(f"Required Skills : {required_display}")
    print(f"Preferred Skills: {preferred_display}")
    print(f"Min Experience  : {min_exp_display}")
    print(f"Total Candidates: {len(ranked_candidates)}")
    print(separator)

    if not ranked_candidates:
        print("No candidates found to evaluate.")
        print(separator)
        return

    # Compute dynamic widths so candidate names and missing_fields are never truncated
    name_width = max(
        9,
        max(len(item["candidate_name"]) for item in ranked_candidates),
    )
    missing_width = max(
        14,
        max(len(_format_list(item["missing_fields"])) for item in ranked_candidates),
    )

    header = (
        f"{'Rank':<5} | {'Candidate':<{name_width}} | {'Score':<7} | "
        f"{'Missing Fields':<{missing_width}} | {'Recommendation'}"
    )
    print(header)
    print(sub_separator)

    for item in ranked_candidates:
        missing_str = _format_list(item["missing_fields"])
        print(
            f"#{item['rank']:<4} | {item['candidate_name']:<{name_width}} | "
            f"{item['score']:>6.1f}% | {missing_str:<{missing_width}} | {item['recommendation']}"
        )

    print(separator)
    print("\nDETAILED CANDIDATE BREAKDOWN")
    print(sub_separator)

    for item in ranked_candidates:
        print(
            f"Rank #{item['rank']}: {item['candidate_name']} ({item['file_name']}) "
            f"- Score: {item['score']:.1f}/100"
        )
        print(f"  Matched Req.   : {_format_list(item['matched_required_skills'])}")
        print(f"  Missing Req.   : {_format_list(item['missing_required_skills'])}")
        print(f"  Matched Pref.  : {_format_list(item['matched_preferred_skills'])}")
        print(f"  Matched Skills : {_format_list(item['matched_skills'])}")
        print(f"  Missing Fields : {_format_list(item['missing_fields'])}")
        print(f"  Recommendation : {item['recommendation']}")
        ai_eval = item.get("ai_evaluation")
        if ai_eval and ai_eval.get("summary"):
            print(f"  AI Summary     : {ai_eval['summary']}")
        print(sub_separator)


def save_markdown_report(
    job_desc: dict, ranked_candidates: list[dict], output_path: Path
) -> Path:
    """Save the evaluation report as a formatted Markdown document."""
    required_display = ", ".join(" or ".join(g) for g in job_desc["required_skills"]) or "None"
    preferred_display = ", ".join(" or ".join(g) for g in job_desc["preferred_skills"]) or "None"
    min_exp_display = _format_min_experience(job_desc["min_years_experience"])
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = [
        "# AI Resume Screening Evaluation Report",
        "",
        f"- **Target Role:** {job_desc['role']}",
        f"- **Generated At:** {generated_at}",
        f"- **Required Skills:** {required_display}",
        f"- **Preferred Skills:** {preferred_display}",
        f"- **Minimum Experience:** {min_exp_display}",
        f"- **Total Candidates Evaluated:** {len(ranked_candidates)}",
        "",
        "## Candidate Ranking Summary",
        "",
        "| Rank | Candidate | File | Match Score | Matched Skills | Missing Fields | Final Recommendation |",
        "|---:|---|---|---:|---|---|---|",
    ]

    for item in ranked_candidates:
        matched_str = _format_list(item["matched_skills"])
        missing_str = _format_list(item["missing_fields"])
        lines.append(
            f"| #{item['rank']} | {item['candidate_name']} | `{item['file_name']}` | "
            f"{item['score']:.1f}% | {matched_str} | {missing_str} | {item['recommendation']} |"
        )

    lines.extend(["", "## Detailed Candidate Evaluations", ""])

    for item in ranked_candidates:
        lines.extend(
            [
                f"### #{item['rank']} — {item['candidate_name']} (`{item['file_name']}`)",
                f"- **Match Score:** {item['score']:.1f} / 100",
                f"- **Matched Required Skills:** {_format_list(item['matched_required_skills'])}",
                f"- **Missing Required Skills:** {_format_list(item['missing_required_skills'])}",
                f"- **Matched Preferred Skills:** {_format_list(item['matched_preferred_skills'])}",
                f"- **Matched Skills:** {_format_list(item['matched_skills'])}",
                f"- **Relevant Experience:** {item['relevant_years_experience']:.1f} year(s)",
                f"- **Missing Fields:** {_format_list(item['missing_fields'])}",
                f"- **Final Recommendation:** {item['recommendation']}",
            ]
        )
        ai_eval = item.get("ai_evaluation")
        if ai_eval and ai_eval.get("summary"):
            lines.append(f"- **AI Summary ({ai_eval.get('model', 'Claude')}):** {ai_eval['summary']}")
            if ai_eval.get("strengths"):
                lines.append(f"- **AI Strengths:** {'; '.join(ai_eval['strengths'])}")
            if ai_eval.get("gaps"):
                lines.append(f"- **AI Gaps:** {'; '.join(ai_eval['gaps'])}")
            if ai_eval.get("interview_questions"):
                lines.append(
                    "- **Suggested Interview Questions:** "
                    + " | ".join(ai_eval["interview_questions"])
                )
        lines.append("")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def save_json_report(
    job_desc: dict,
    ranked_candidates: list[dict],
    output_path: Path,
    batch_metadata: dict | None = None,
) -> Path:
    """Save the structured evaluation results as JSON."""
    payload = {
        "role": job_desc["role"],
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "required_skills": [" or ".join(g) for g in job_desc["required_skills"]],
        "preferred_skills": [" or ".join(g) for g in job_desc["preferred_skills"]],
        "min_years_experience": job_desc["min_years_experience"],
        "total_candidates": len(ranked_candidates),
        "candidates": ranked_candidates,
    }
    if batch_metadata is not None:
        payload["ai_batch"] = batch_metadata

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output_path


def generate_report(
    job_desc: dict,
    ranked_candidates: list[dict],
    reports_dir: str | Path = "reports",
    batch_metadata: dict | None = None,
) -> tuple[Path, Path]:
    """
    Display the report in the console and save both Markdown and JSON files
    inside `reports/`.
    """
    reports_path = Path(reports_dir)
    print_console_report(job_desc, ranked_candidates)

    md_path = save_markdown_report(
        job_desc, ranked_candidates, reports_path / "evaluation_report.md"
    )
    json_path = save_json_report(
        job_desc,
        ranked_candidates,
        reports_path / "evaluation_report.json",
        batch_metadata=batch_metadata,
    )

    print(f"\nReport saved to:\n  - {md_path}\n  - {json_path}")
    return md_path, json_path
