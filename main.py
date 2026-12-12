"""
Main Entry Point - Multi-Agent AI Resume Screening System
---------------------------------------------------------
Runs the full screening pipeline:
  1. Resume Parser Agent  -> Extracts raw text & structured fields from PDFs
  2. Ranking Agent        -> Dynamically reads job_description.txt & ranks candidates
  3. Claude Batch Agent   -> Optional Anthropic Message Batches AI evaluation (if ANTHROPIC_API_KEY is set)
  4. Report Agent         -> Prints evaluation report & saves reports/evaluation_report.md/.json

Editing `job_description.txt` and re-running `main.py` automatically
re-evaluates and re-ranks all candidates against the updated criteria.
"""

from pathlib import Path

from claude_batch_agent import evaluate_resumes_with_claude_batch
from ranking_agent import rank_candidates
from report_agent import generate_report
from resume_parser import parse_resumes


def main() -> None:
    """Execute the end-to-end AI Resume Screening pipeline."""
    base_dir = Path(__file__).resolve().parent
    resumes_folder = base_dir / "resumes"
    jd_file = base_dir / "job_description.txt"
    reports_dir = base_dir / "reports"

    print("=== Multi-Agent AI Resume Screening System ===\n")

    # Agent 1: Parse PDF resumes and flag any missing fields
    print(f"[1/4] Parsing resumes from '{resumes_folder.name}/'...")
    parsed_resumes = parse_resumes(resumes_folder)

    if not parsed_resumes:
        print("No resumes found to rank. Add PDFs to 'resumes/' and try again.")
        return

    # Agent 2: Dynamically load job_description.txt and score/rank candidates
    print(f"[2/4] Scoring and ranking {len(parsed_resumes)} candidate(s) against '{jd_file.name}'...")
    job_desc, ranked_candidates = rank_candidates(parsed_resumes, jd_file)

    # Agent 3: Optional Anthropic Message Batches evaluation (when ANTHROPIC_API_KEY is set)
    print("[3/4] Checking Anthropic Claude Batch evaluation...")
    ranked_candidates, batch_metadata = evaluate_resumes_with_claude_batch(
        parsed_resumes, ranked_candidates, job_desc
    )
    if batch_metadata.get("status") == "completed":
        print(
            f"      Claude batch '{batch_metadata['batch_id']}' completed "
            f"({batch_metadata['requests_submitted']} resume(s), model: {batch_metadata['model']})."
        )
    else:
        print(f"      Skipped/Notice: {batch_metadata.get('reason', batch_metadata.get('status'))}")

    # Agent 4: Generate console and saved evaluation reports
    print("[4/4] Generating evaluation report...\n")
    generate_report(job_desc, ranked_candidates, reports_dir, batch_metadata=batch_metadata)


if __name__ == "__main__":
    main()
