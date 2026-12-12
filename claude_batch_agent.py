"""
Claude Batch Evaluation Agent
-----------------------------
Integrates Anthropic's Message Batches API (`client.messages.batches.create`)
to generate AI-powered candidate summaries, strengths, skill gaps, and tailored
interview questions in a single batch call.

Requires `ANTHROPIC_API_KEY` in the environment (or passed explicitly).
When no API key is configured, this agent skips gracefully so the local
screening pipeline continues to work offline.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

try:
    import anthropic
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request

    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False


DEFAULT_CLAUDE_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")


def is_claude_configured(api_key: str | None = None) -> bool:
    """Return True if the `anthropic` SDK is installed and an API key is available."""
    resolved_key = (api_key or os.environ.get("ANTHROPIC_API_KEY", "")).strip()
    return ANTHROPIC_AVAILABLE and bool(resolved_key)


def _make_custom_id(index: int, file_name: str) -> str:
    """
    Build a batch-safe `custom_id` matching Anthropic's `[a-zA-Z0-9_-]{1,64}` rule.
    """
    stem = re.sub(r"[^a-zA-Z0-9_-]", "_", Path(file_name).stem).strip("_-")
    stem = stem[:45] if stem else "resume"
    return f"cand_{index}_{stem}"


def _build_evaluation_prompt(resume: dict, job_desc: dict) -> str:
    """Construct a structured prompt asking Claude to evaluate a single candidate."""
    required_str = ", ".join(" or ".join(g) for g in job_desc["required_skills"]) or "None"
    preferred_str = ", ".join(" or ".join(g) for g in job_desc["preferred_skills"]) or "None"
    resume_excerpt = (resume.get("text") or "")[:4000]

    return (
        "You are an AI technical recruiter assisting with resume screening.\n"
        "Evaluate the candidate ONLY against the target role and skills below. "
        "Ignore unrelated non-technical experience.\n\n"
        f"Target Role: {job_desc['role']}\n"
        f"Required Skills: {required_str}\n"
        f"Preferred Skills: {preferred_str}\n\n"
        "Respond strictly with valid JSON (no markdown fences) using these keys:\n"
        "{\n"
        '  "summary": "1-2 sentence objective fit summary",\n'
        '  "strengths": ["up to 3 concise job-relevant strengths"],\n'
        '  "gaps": ["up to 3 concise gaps or missing requirements"],\n'
        '  "interview_questions": ["2 tailored technical interview questions"]\n'
        "}\n\n"
        f"Candidate Resume ({resume.get('file_name', 'unknown.pdf')}):\n"
        f"{resume_excerpt}"
    )


def _extract_json_payload(raw_text: str) -> dict:
    """Parse JSON returned by Claude, stripping optional markdown code fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return {
                "summary": str(parsed.get("summary", "")).strip(),
                "strengths": [str(x) for x in parsed.get("strengths", []) if x],
                "gaps": [str(x) for x in parsed.get("gaps", []) if x],
                "interview_questions": [
                    str(x) for x in parsed.get("interview_questions", []) if x
                ],
            }
    except json.JSONDecodeError:
        pass

    return {
        "summary": cleaned,
        "strengths": [],
        "gaps": [],
        "interview_questions": [],
    }


def build_batch_requests(
    parsed_resumes: list[dict],
    job_desc: dict,
    model: str = DEFAULT_CLAUDE_MODEL,
) -> tuple[list, dict[str, str]]:
    """
    Create Anthropic Message Batch `Request` objects for all successfully parsed resumes.
    Returns `(requests, id_to_filename)`.
    """
    if not ANTHROPIC_AVAILABLE:
        raise ImportError(
            "The 'anthropic' package is not installed. Run: pip install -r requirements.txt"
        )

    requests: list[Request] = []
    id_to_filename: dict[str, str] = {}

    for index, resume in enumerate(parsed_resumes, start=1):
        if resume.get("status") != "success":
            continue

        custom_id = _make_custom_id(index, resume.get("file_name", f"resume_{index}"))
        id_to_filename[custom_id] = resume.get("file_name", "")

        requests.append(
            Request(
                custom_id=custom_id,
                params=MessageCreateParamsNonStreaming(
                    model=model,
                    max_tokens=1024,
                    messages=[
                        {
                            "role": "user",
                            "content": _build_evaluation_prompt(resume, job_desc),
                        }
                    ],
                ),
            )
        )

    return requests, id_to_filename


def evaluate_resumes_with_claude_batch(
    parsed_resumes: list[dict],
    ranked_candidates: list[dict],
    job_desc: dict,
    api_key: str | None = None,
    model: str = DEFAULT_CLAUDE_MODEL,
    poll_interval: float = 2.0,
    timeout_seconds: float = 180.0,
) -> tuple[list[dict], dict]:
    """
    Submit all parsed resumes as a single Anthropic Message Batch, wait for
    completion, and attach each candidate's AI evaluation to `ranked_candidates`.

    Returns `(updated_candidates, batch_metadata)`.
    """
    resolved_key = (api_key or os.environ.get("ANTHROPIC_API_KEY", "")).strip()

    if not ANTHROPIC_AVAILABLE:
        return ranked_candidates, {
            "enabled": False,
            "status": "skipped",
            "reason": "The 'anthropic' package is not installed.",
        }

    if not resolved_key:
        return ranked_candidates, {
            "enabled": False,
            "status": "skipped",
            "reason": "ANTHROPIC_API_KEY is not set; using local deterministic ranking only.",
        }

    requests, id_to_filename = build_batch_requests(parsed_resumes, job_desc, model=model)
    if not requests:
        return ranked_candidates, {
            "enabled": True,
            "status": "skipped",
            "reason": "No readable resumes available to submit to Claude.",
        }

    try:
        client = anthropic.Anthropic(api_key=resolved_key)
        message_batch = client.messages.batches.create(requests=requests)
        batch_id = message_batch.id

        # Poll until Anthropic finishes processing the batch or timeout is reached
        deadline = time.monotonic() + timeout_seconds
        while getattr(message_batch, "processing_status", "") != "ended":
            if time.monotonic() >= deadline:
                return ranked_candidates, {
                    "enabled": True,
                    "status": "timeout",
                    "batch_id": batch_id,
                    "model": model,
                    "reason": f"Batch {batch_id} did not finish within {timeout_seconds:.0f}s.",
                }
            time.sleep(poll_interval)
            message_batch = client.messages.batches.retrieve(batch_id)

        # Collect results keyed by file_name
        evaluations_by_file: dict[str, dict] = {}
        error_count = 0

        for entry in client.messages.batches.results(batch_id):
            file_name = id_to_filename.get(entry.custom_id, "")
            if not file_name:
                continue

            result_obj = entry.result
            if getattr(result_obj, "type", "") == "succeeded":
                text_parts = [
                    block.text
                    for block in result_obj.message.content
                    if getattr(block, "type", "") == "text"
                ]
                ai_data = _extract_json_payload("\n".join(text_parts))
                ai_data["model"] = model
                ai_data["status"] = "succeeded"
                evaluations_by_file[file_name] = ai_data
            else:
                error_count += 1
                evaluations_by_file[file_name] = {
                    "status": getattr(result_obj, "type", "errored"),
                    "summary": "Claude batch request did not succeed for this resume.",
                    "strengths": [],
                    "gaps": [],
                    "interview_questions": [],
                    "model": model,
                }

        for candidate in ranked_candidates:
            file_name = candidate.get("file_name", "")
            if file_name in evaluations_by_file:
                candidate["ai_evaluation"] = evaluations_by_file[file_name]

        return ranked_candidates, {
            "enabled": True,
            "status": "completed",
            "batch_id": batch_id,
            "model": model,
            "requests_submitted": len(requests),
            "errors": error_count,
        }

    except Exception as exc:
        return ranked_candidates, {
            "enabled": True,
            "status": "error",
            "model": model,
            "reason": f"Anthropic batch evaluation failed: {exc}",
        }
