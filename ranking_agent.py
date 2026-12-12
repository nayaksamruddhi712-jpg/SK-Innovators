"""
Ranking Agent Module
--------------------
Dynamically reads `job_description.txt`, matches only job-relevant skills
from parsed resumes (ignoring irrelevant experience such as Chef or Retail
Cashier), and scores and ranks all candidates from best to worst fit.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from resume_parser import KNOWN_TECH_SKILLS


# Skill aliases so equivalent terms in resumes satisfy job requirements
SKILL_ALIASES: dict[str, list[str]] = {
    "python": ["python"],
    "fastapi": ["fastapi"],
    "django": ["django"],
    "flask": ["flask"],
    "sql": ["sql", "postgresql", "mysql", "sqlite", "bigquery"],
    "postgresql": ["postgresql", "postgres"],
    "mysql": ["mysql"],
    "git": ["git", "github", "gitlab"],
    "rest apis": ["rest apis", "rest api", "restful apis", "restful api", "rest services"],
    "docker": ["docker", "dockerfile", "dockerfiles"],
    "kubernetes": ["kubernetes", "k8s"],
    "aws": ["aws", "amazon web services"],
    "pytest": ["pytest"],
    "redis": ["redis"],
    "ci/cd": ["ci/cd", "github actions", "jenkins", "gitlab ci"],
    "linux": ["linux", "ubuntu", "bash"],
    "react": ["react", "next.js"],
    "typescript": ["typescript"],
    "javascript": ["javascript", "es6+"],
    "node.js": ["node.js", "nodejs", "express", "express.js"],
    "java": ["java"],
    "spring boot": ["spring boot"],
}

# Keywords indicating software / technical work experience
TECH_EXPERIENCE_KEYWORDS = {
    "software",
    "developer",
    "engineer",
    "backend",
    "full-stack",
    "fullstack",
    "frontend",
    "python",
    "fastapi",
    "django",
    "flask",
    "api",
    "apis",
    "microservice",
    "microservices",
    "sql",
    "database",
    "postgresql",
    "mysql",
    "git",
    "docker",
    "kubernetes",
    "aws",
    "ci/cd",
    "pytest",
    "qa",
    "automation",
    "web",
    "react",
    "node.js",
    "java",
    "spring",
    "data analyst",
    "etl",
    "intern",
    "coding",
    "programming",
}

# Stronger alignment keywords that match core backend/software engineering roles
CORE_ROLE_KEYWORDS = {
    "software developer",
    "software engineer",
    "backend",
    "full-stack",
    "fullstack",
    "fastapi",
    "django",
    "flask",
    "rest api",
    "rest apis",
    "microservices",
    "spring boot",
}


def _parse_requirement_groups(raw_lines: list[str]) -> list[list[str]]:
    """
    Parse comma/newline-separated skills into requirement groups.
    Supports 'OR' alternatives on a single item, e.g. 'FastAPI or Django' -> ['FastAPI', 'Django'].
    """
    groups: list[list[str]] = []
    combined = ", ".join(line.strip() for line in raw_lines if line.strip())
    for item in combined.split(","):
        cleaned = item.strip(" .;-")
        if not cleaned:
            continue
        # Split alternatives like "FastAPI or Django"
        alternatives = [
            alt.strip()
            for alt in re.split(r"\s+\bor\b\s+", cleaned, flags=re.IGNORECASE)
            if alt.strip()
        ]
        if alternatives:
            groups.append(alternatives)
    return groups


def load_job_description(jd_path: str | Path = "job_description.txt") -> dict:
    """
    Read and parse `job_description.txt` freshly so any edits take effect immediately.

    Returns a dictionary with:
        - role (str)
        - required_skills (list[list[str]]): Each inner list is an OR-group
        - preferred_skills (list[list[str]])
        - min_years_experience (float)
        - raw_text (str)
    """
    path = Path(jd_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Job description file not found at '{path}'. "
            "Please create job_description.txt before running the ranking agent."
        )

    raw_text = path.read_text(encoding="utf-8")
    role = "Software Developer"
    required_lines: list[str] = []
    preferred_lines: list[str] = []
    experience_lines: list[str] = []
    current_section: str | None = None

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        lower_line = line.lower()
        if lower_line.startswith("role:"):
            role = line.split(":", 1)[1].strip() or role
            current_section = None
        elif lower_line.startswith("required skills:"):
            after_colon = line.split(":", 1)[1].strip()
            if after_colon:
                required_lines.append(after_colon)
            current_section = "required"
        elif lower_line.startswith("preferred skills:") or lower_line.startswith("nice to have:"):
            after_colon = line.split(":", 1)[1].strip()
            if after_colon:
                preferred_lines.append(after_colon)
            current_section = "preferred"
        elif lower_line.startswith("minimum experience:") or lower_line.startswith("experience:"):
            after_colon = line.split(":", 1)[1].strip()
            if after_colon:
                experience_lines.append(after_colon)
            current_section = "experience"
        elif lower_line.startswith("job description:") or lower_line.startswith("description:"):
            current_section = "description"
        else:
            if current_section == "required":
                required_lines.append(line)
            elif current_section == "preferred":
                preferred_lines.append(line)
            elif current_section == "experience":
                experience_lines.append(line)

    required_skills = _parse_requirement_groups(required_lines)
    preferred_skills = _parse_requirement_groups(preferred_lines)

    # Fallback: if no explicit "Required Skills:" section exists, auto-detect from text
    if not required_skills:
        detected = []
        for skill in KNOWN_TECH_SKILLS:
            escaped = re.escape(skill)
            if re.search(rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])", raw_text, re.IGNORECASE):
                detected.append([skill])
        required_skills = detected

    # Extract minimum years of experience (e.g., "2+ years")
    min_years = 0.0
    exp_text = " ".join(experience_lines) or raw_text
    years_match = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*years?", exp_text, re.IGNORECASE)
    if years_match:
        min_years = float(years_match.group(1))

    return {
        "role": role,
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "min_years_experience": min_years,
        "raw_text": raw_text,
    }


def _candidate_has_skill(candidate_skills_lower: set[str], candidate_text_lower: str, target_skill: str) -> bool:
    """
    Check whether a candidate possesses `target_skill` (or a recognized alias),
    ignoring unrelated non-technical terms.
    """
    target_key = target_skill.strip().lower()
    aliases = SKILL_ALIASES.get(target_key, [target_key])

    for alias in aliases:
        # Check extracted skills list first
        for cand_skill in candidate_skills_lower:
            if alias == cand_skill or re.search(
                rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", cand_skill
            ):
                return True

        # Fallback: check raw text with word boundaries for multi-word / canonical skills
        if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", candidate_text_lower):
            return True

    return False


def _match_skill_groups(
    skill_groups: list[list[str]],
    candidate_skills_lower: set[str],
    candidate_text_lower: str,
) -> tuple[list[str], list[str]]:
    """
    Evaluate a list of skill OR-groups against a candidate's profile.
    Returns (matched_labels, missing_labels).
    """
    matched: list[str] = []
    missing: list[str] = []

    for group in skill_groups:
        matched_in_group = [
            option
            for option in group
            if _candidate_has_skill(candidate_skills_lower, candidate_text_lower, option)
        ]
        if matched_in_group:
            # Show the specific skill(s) the candidate matched from the OR-group
            for item in matched_in_group:
                if item not in matched:
                    matched.append(item)
        else:
            missing.append(" or ".join(group))

    return matched, missing


def _estimate_relevant_experience(resume: dict, job_desc: dict) -> tuple[float, float]:
    """
    Estimate relevant software/role years of experience and role alignment (0.0 to 1.0).
    Completely ignores irrelevant careers such as Chef or Retail Cashier.
    """
    experience_text = (resume.get("experience") or "").strip()
    full_text = (resume.get("text") or "").strip()
    combined_lower = f"{experience_text}\n{full_text}".lower()

    if not experience_text:
        return 0.0, 0.0

    exp_lower = experience_text.lower()

    # Check if the experience section actually discusses software/technical work
    has_tech_exp = any(
        re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", exp_lower)
        for kw in TECH_EXPERIENCE_KEYWORDS
    )
    if not has_tech_exp:
        return 0.0, 0.0

    # Estimate years ONLY from relevant technical experience
    years = 0.0
    explicit_years = [
        float(m.group(1))
        for m in re.finditer(r"(\d+(?:\.\d+)?)\s*\+?\s*years?", combined_lower)
    ]
    if explicit_years:
        years = max(explicit_years)
    else:
        # Fallback: compute approximate span from year ranges in experience section
        current_year = datetime.now().year
        range_matches = re.findall(
            r"\b(20\d{2}|19\d{2})\s*[-–]\s*(20\d{2}|19\d{2}|present|current)\b",
            exp_lower,
        )
        total_span = 0.0
        for start_str, end_str in range_matches:
            start_year = int(start_str)
            end_year = current_year if end_str in {"present", "current"} else int(end_str)
            if end_year >= start_year:
                total_span += max(0.5, float(end_year - start_year))
        if total_span > 0:
            years = total_span
        elif "intern" in exp_lower:
            years = 0.5

    # Role alignment: higher if experience aligns with target role & core backend/dev terms
    role_tokens = {
        word
        for word in re.findall(r"[a-z0-9+#.-]+", job_desc["role"].lower())
        if len(word) > 2
    }
    has_core_alignment = any(kw in exp_lower for kw in CORE_ROLE_KEYWORDS) or any(
        token in exp_lower for token in role_tokens
    )
    alignment = 1.0 if has_core_alignment else 0.5
    return years, alignment


def _determine_recommendation(
    status: str,
    score: float,
    matched_required_count: int,
    matched_preferred_count: int,
    total_required_count: int,
    missing_fields: list[str],
) -> str:
    """Return a clear, human-readable hiring recommendation for the candidate."""
    if status != "success":
        return "Reject - Unreadable or Empty PDF"

    if matched_required_count == 0 and matched_preferred_count == 0:
        return "Not Recommended - Irrelevant Experience"

    req_ratio = (
        matched_required_count / total_required_count if total_required_count else 0.0
    )
    has_missing_critical = any(
        field in {"email", "phone", "education"} for field in missing_fields
    )

    if score >= 75.0 and req_ratio >= 0.75:
        if has_missing_critical:
            return "Strong Technical Match - Request Missing Info"
        return "Strong Match - Shortlist for Interview"

    if score >= 45.0:
        if has_missing_critical:
            return "Partial Match - Request Missing Info"
        return "Partial Match - Consider for Review"

    return "Weak Match - Not Recommended"


def evaluate_candidate(resume: dict, job_desc: dict) -> dict:
    """
    Score a single parsed resume against the loaded job description.
    """
    missing_fields = list(resume.get("missing_fields", []))

    if resume.get("status") != "success":
        return {
            "candidate_name": resume.get("candidate_name", resume.get("file_name", "Unknown")),
            "file_name": resume.get("file_name", ""),
            "email": resume.get("email"),
            "phone": resume.get("phone"),
            "score": 0.0,
            "matched_required_skills": [],
            "missing_required_skills": [" or ".join(g) for g in job_desc["required_skills"]],
            "matched_preferred_skills": [],
            "matched_skills": [],
            "relevant_years_experience": 0.0,
            "missing_fields": missing_fields,
            "recommendation": _determine_recommendation(
                resume.get("status", "error"),
                0.0,
                0,
                0,
                len(job_desc["required_skills"]),
                missing_fields,
            ),
        }

    candidate_skills_lower = {s.lower() for s in resume.get("skills", [])}
    candidate_text_lower = (resume.get("text") or "").lower()

    matched_req, missing_req = _match_skill_groups(
        job_desc["required_skills"], candidate_skills_lower, candidate_text_lower
    )
    matched_pref, _ = _match_skill_groups(
        job_desc["preferred_skills"], candidate_skills_lower, candidate_text_lower
    )

    total_req = len(job_desc["required_skills"])
    total_pref = len(job_desc["preferred_skills"])

    req_ratio = (total_req - len(missing_req)) / total_req if total_req > 0 else 0.0
    pref_ratio = len(matched_pref) / total_pref if total_pref > 0 else 0.0

    # Dynamic weight distribution (65% required, 20% preferred, 15% relevant experience)
    req_weight = 65.0 if total_pref > 0 else 85.0
    pref_weight = 20.0 if total_pref > 0 else 0.0
    exp_weight = 15.0

    req_score = req_ratio * req_weight
    pref_score = pref_ratio * pref_weight

    relevant_years, alignment = _estimate_relevant_experience(resume, job_desc)
    min_years = job_desc["min_years_experience"]

    if req_ratio == 0.0 and pref_ratio == 0.0:
        # Ignore irrelevant background completely (e.g., Chef or Retail Cashier)
        exp_score = 0.0
        relevant_years = 0.0
    else:
        years_ratio = (
            min(1.0, relevant_years / min_years) if min_years > 0 else (1.0 if relevant_years > 0 else 0.5)
        )
        # Scale experience points by required-skill relevance so unrelated roles don't get inflated
        raw_exp_score = exp_weight * (0.65 * years_ratio + 0.35 * alignment)
        exp_score = raw_exp_score * max(req_ratio, 0.25 if pref_ratio > 0 else 0.0)

    total_score = req_score + pref_score + exp_score

    # Apply a small completeness deduction for missing critical contact/education fields
    critical_missing_count = sum(
        1 for field in missing_fields if field in {"email", "phone", "education"}
    )
    if total_score > 0 and critical_missing_count > 0:
        total_score = max(0.0, total_score - min(10.0, 5.0 * critical_missing_count))

    total_score = round(min(100.0, total_score), 1)

    # Combine matched required + preferred skills without duplicates
    all_matched_skills: list[str] = []
    for skill in matched_req + matched_pref:
        if skill not in all_matched_skills:
            all_matched_skills.append(skill)

    recommendation = _determine_recommendation(
        status=resume["status"],
        score=total_score,
        matched_required_count=total_req - len(missing_req),
        matched_preferred_count=len(matched_pref),
        total_required_count=total_req,
        missing_fields=missing_fields,
    )

    return {
        "candidate_name": resume.get("candidate_name", resume.get("file_name", "Unknown")),
        "file_name": resume.get("file_name", ""),
        "email": resume.get("email"),
        "phone": resume.get("phone"),
        "score": total_score,
        "matched_required_skills": matched_req,
        "missing_required_skills": missing_req,
        "matched_preferred_skills": matched_pref,
        "matched_skills": all_matched_skills,
        "relevant_years_experience": round(relevant_years, 1),
        "missing_fields": missing_fields,
        "recommendation": recommendation,
    }


def rank_candidates(
    parsed_resumes: list[dict], jd_path: str | Path = "job_description.txt"
) -> tuple[dict, list[dict]]:
    """
    Evaluate all parsed resumes against `job_description.txt` and sort them
    from highest match score to lowest.
    """
    job_desc = load_job_description(jd_path)
    evaluations = [evaluate_candidate(resume, job_desc) for resume in parsed_resumes]

    # Sort best to worst: primary by score desc, secondary by required skills matched desc
    evaluations.sort(
        key=lambda item: (
            item["score"],
            len(item["matched_required_skills"]),
            len(item["matched_preferred_skills"]),
        ),
        reverse=True,
    )

    for rank, evaluation in enumerate(evaluations, start=1):
        evaluation["rank"] = rank

    return job_desc, evaluations
