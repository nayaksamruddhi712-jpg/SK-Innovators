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

from resume_parser import KNOWN_TECH_SKILLS, split_into_sections


# Bidirectional alias groups: any spelling in a group matches any other spelling
# in the same group (whether in job_description.txt or in a candidate resume).
ALIAS_GROUPS: list[list[str]] = [
    ["python"],
    ["fastapi"],
    ["django"],
    ["flask"],
    ["sql", "postgresql", "postgres", "mysql", "sqlite", "bigquery"],
    ["postgresql", "postgres"],
    ["mysql"],
    ["git", "github", "gitlab"],
    ["rest apis", "rest api", "restful apis", "restful api", "rest services", "rest service"],
    ["docker", "dockerfile", "dockerfiles"],
    ["kubernetes", "k8s"],
    ["aws", "amazon web services"],
    ["pytest"],
    ["redis"],
    ["ci/cd", "ci cd", "github actions", "jenkins", "gitlab ci"],
    ["linux", "ubuntu", "bash"],
    ["react", "reactjs", "react.js", "next.js"],
    ["typescript", "ts"],
    ["javascript", "js", "es6+"],
    ["node.js", "nodejs", "node", "express", "express.js"],
    ["java"],
    ["spring boot", "springboot"],
]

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


def _get_aliases_for_skill(target_skill: str) -> list[str]:
    """
    Return all recognized aliases for `target_skill` using bidirectional lookup.
    If `target_skill` is a specific database like 'PostgreSQL', do not broaden
    it to generic 'SQL'; if `target_skill` is 'SQL', include SQL databases.
    """
    key = target_skill.strip().lower()
    if key == "sql":
        return ALIAS_GROUPS[4]  # ["sql", "postgresql", "postgres", "mysql", "sqlite", "bigquery"]

    matched_terms: list[str] = [key]
    for group in ALIAS_GROUPS:
        # Skip the broad SQL umbrella group unless target is literally "sql"
        if group[0] == "sql":
            continue
        if key in group:
            for term in group:
                if term not in matched_terms:
                    matched_terms.append(term)
    return matched_terms


def _parse_requirement_groups(raw_lines: list[str]) -> list[list[str]]:
    """
    Parse comma/newline-separated skills into requirement groups.
    Supports 'OR' alternatives on a single item, e.g. 'FastAPI or Django' -> ['FastAPI', 'Django'].
    Deduplicates identical groups while preserving order.
    """
    groups: list[list[str]] = []
    seen_signatures: set[tuple[str, ...]] = set()
    combined = ", ".join(line.strip() for line in raw_lines if line.strip())

    for item in combined.split(","):
        cleaned = item.strip(" .;-")
        if not cleaned:
            continue
        # Split alternatives like "FastAPI or Django" or "FastAPI / Django"
        alternatives = [
            alt.strip()
            for alt in re.split(r"\s+(?:\bor\b|/)\s+", cleaned, flags=re.IGNORECASE)
            if alt.strip()
        ]
        if alternatives:
            signature = tuple(sorted(alt.lower() for alt in alternatives))
            if signature not in seen_signatures:
                seen_signatures.add(signature)
                groups.append(alternatives)

    return groups


def load_job_description(jd_path: str | Path = "job_description.txt") -> dict:
    """
    Read and parse `job_description.txt` freshly so any edits take effect immediately.

    `min_years_experience` is set ONLY when explicitly specified via a
    `Minimum Experience:` / `Min Experience:` / `Required Experience:` section.
    Otherwise it remains `None` (no minimum years requirement enforced).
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
        elif (
            lower_line.startswith("minimum experience:")
            or lower_line.startswith("min experience:")
            or lower_line.startswith("required experience:")
        ):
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

    # Prevent exact overlap between required and preferred skill groups
    required_signatures = {
        tuple(sorted(opt.lower() for opt in group)) for group in required_skills
    }
    preferred_skills = [
        group
        for group in preferred_skills
        if tuple(sorted(opt.lower() for opt in group)) not in required_signatures
    ]

    # Extract minimum years ONLY if explicitly specified in an experience requirement line
    min_years: float | None = None
    if experience_lines:
        exp_text = " ".join(experience_lines)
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


def _candidate_has_skill(
    candidate_skills_lower: set[str], candidate_text_lower: str, target_skill: str
) -> bool:
    """
    Check whether a candidate possesses `target_skill` (or a recognized alias),
    ignoring unrelated non-technical terms.
    """
    aliases = _get_aliases_for_skill(target_skill)

    for alias in aliases:
        pattern = re.compile(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])")
        for cand_skill in candidate_skills_lower:
            if alias == cand_skill or pattern.search(cand_skill):
                return True

        if pattern.search(candidate_text_lower):
            return True

    return False


def _match_skill_groups(
    skill_groups: list[list[str]],
    candidate_skills_lower: set[str],
    candidate_text_lower: str,
) -> tuple[list[str], list[str], int]:
    """
    Evaluate a list of skill OR-groups against a candidate's profile.
    Returns (matched_labels, missing_labels, satisfied_group_count).
    """
    matched: list[str] = []
    missing: list[str] = []
    satisfied_count = 0

    for group in skill_groups:
        matched_in_group = [
            option
            for option in group
            if _candidate_has_skill(candidate_skills_lower, candidate_text_lower, option)
        ]
        if matched_in_group:
            satisfied_count += 1
            for item in matched_in_group:
                if item not in matched:
                    matched.append(item)
        else:
            missing.append(" or ".join(group))

    return matched, missing, satisfied_count


def _estimate_relevant_experience(resume: dict, job_desc: dict) -> tuple[float, float]:
    """
    Estimate relevant software/role years of experience and role alignment (0.0 to 1.0).
    Only inspects summary/experience sections (never education) and completely
    ignores irrelevant careers such as Chef or Retail Cashier.
    """
    experience_text = (resume.get("experience") or "").strip()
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

    # Inspect summary + experience sections only (avoid counting degree years in Education)
    sections = split_into_sections(resume.get("text") or "")
    summary_text = "\n".join(sections.get("summary", []))
    relevant_exp_scope = f"{summary_text}\n{experience_text}".lower()

    years = 0.0
    explicit_years = [
        float(m.group(1))
        for m in re.finditer(r"(\d+(?:\.\d+)?)\s*\+?\s*years?", relevant_exp_scope)
    ]
    if explicit_years:
        years = max(explicit_years)
    else:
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


def _compute_weights(total_req: int, total_pref: int) -> tuple[float, float, float]:
    """
    Allocate consistent scoring weights totaling 100.0 points across
    (required_skills, preferred_skills, relevant_experience).
    """
    exp_weight = 15.0
    if total_req > 0 and total_pref > 0:
        return 65.0, 20.0, exp_weight
    if total_req > 0:
        return 85.0, 0.0, exp_weight
    if total_pref > 0:
        return 0.0, 85.0, exp_weight
    return 0.0, 0.0, 100.0


def evaluate_candidate(resume: dict, job_desc: dict) -> dict:
    """
    Score a single parsed resume consistently against the loaded job description.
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

    matched_req, missing_req, satisfied_req_count = _match_skill_groups(
        job_desc["required_skills"], candidate_skills_lower, candidate_text_lower
    )
    matched_pref, _, satisfied_pref_count = _match_skill_groups(
        job_desc["preferred_skills"], candidate_skills_lower, candidate_text_lower
    )

    # Combine matched required + preferred skills without duplicates
    all_matched_skills: list[str] = []
    for skill in matched_req + matched_pref:
        if skill not in all_matched_skills:
            all_matched_skills.append(skill)

    # Safety invariant: missing_required_skills must never contradict matched skills
    matched_lower = {skill.lower() for skill in all_matched_skills}
    consistent_missing_req: list[str] = []
    for missing_entry in missing_req:
        options = [opt.strip().lower() for opt in missing_entry.split(" or ")]
        if any(opt in matched_lower for opt in options):
            # Reconcile any unexpected alias overlap into matched_req
            for opt in missing_entry.split(" or "):
                opt_clean = opt.strip()
                if opt_clean.lower() in matched_lower and opt_clean not in matched_req:
                    matched_req.append(opt_clean)
            satisfied_req_count += 1
        else:
            consistent_missing_req.append(missing_entry)
    missing_req = consistent_missing_req

    total_req = len(job_desc["required_skills"])
    total_pref = len(job_desc["preferred_skills"])

    req_ratio = satisfied_req_count / total_req if total_req > 0 else 0.0
    pref_ratio = satisfied_pref_count / total_pref if total_pref > 0 else 0.0

    req_weight, pref_weight, exp_weight = _compute_weights(total_req, total_pref)
    req_score = req_ratio * req_weight
    pref_score = pref_ratio * pref_weight

    relevant_years, alignment = _estimate_relevant_experience(resume, job_desc)
    min_years = job_desc["min_years_experience"]

    if satisfied_req_count == 0 and satisfied_pref_count == 0:
        # Ignore irrelevant background completely (e.g., Chef or Retail Cashier)
        exp_score = 0.0
        relevant_years = 0.0
    else:
        if min_years is not None and min_years > 0:
            years_ratio = min(1.0, relevant_years / min_years)
        else:
            # No minimum years requirement in job_description.txt: do not penalize
            years_ratio = 1.0 if relevant_years > 0 else 0.0

        # Scale experience points by skill relevance so unrelated tech roles aren't inflated
        relevance_factor = req_ratio if total_req > 0 else pref_ratio
        raw_exp_score = exp_weight * (0.65 * years_ratio + 0.35 * alignment)
        exp_score = raw_exp_score * max(relevance_factor, 0.25 if satisfied_pref_count > 0 else 0.0)

    raw_total = req_score + pref_score + exp_score

    # Consistent completeness deduction for missing critical contact/education fields
    critical_missing_count = sum(
        1 for field in missing_fields if field in {"email", "phone", "education"}
    )
    if raw_total > 0 and critical_missing_count > 0:
        raw_total = max(0.0, raw_total - min(10.0, 5.0 * critical_missing_count))

    total_score = round(min(100.0, raw_total), 1)

    recommendation = _determine_recommendation(
        status=resume["status"],
        score=total_score,
        matched_required_count=satisfied_req_count,
        matched_preferred_count=satisfied_pref_count,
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

    # Deterministic sort: score desc, matched required count desc, preferred count desc, name asc
    evaluations.sort(
        key=lambda item: (
            -item["score"],
            -len(item["matched_required_skills"]),
            -len(item["matched_preferred_skills"]),
            item["candidate_name"].lower(),
        )
    )

    for rank, evaluation in enumerate(evaluations, start=1):
        evaluation["rank"] = rank

    return job_desc, evaluations
