"""
Resume Parser Module
--------------------
Reads PDF resumes from a target folder (default: "resumes"), extracts raw
text using the `pypdf` library, parses structured candidate fields
(name, email, phone, skills, experience, education), and explicitly flags
any absent fields in a `missing_fields` list.
"""

from __future__ import annotations

import re
from pathlib import Path

try:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError
except ImportError as exc:
    raise ImportError(
        "The 'pypdf' library is required to run the Resume Parser. "
        "Please install it with: pip install -r requirements.txt"
    ) from exc


# Canonical list of structured fields expected on every candidate resume
REQUIRED_RESUME_FIELDS = (
    "name",
    "email",
    "phone",
    "skills",
    "experience",
    "education",
)

# Common section header aliases mapped to normalized section categories
SECTION_ALIASES = {
    "PROFESSIONAL SUMMARY": "summary",
    "SUMMARY": "summary",
    "PROFILE": "summary",
    "CAREER OBJECTIVE": "summary",
    "OBJECTIVE": "summary",
    "TECHNICAL SKILLS": "skills",
    "SKILLS": "skills",
    "KEY SKILLS": "skills",
    "CORE COMPETENCIES": "skills",
    "COMPETENCIES": "skills",
    "TECHNOLOGIES": "skills",
    "EXPERIENCE": "experience",
    "WORK EXPERIENCE": "experience",
    "PROFESSIONAL EXPERIENCE": "experience",
    "EMPLOYMENT": "experience",
    "EMPLOYMENT HISTORY": "experience",
    "INTERNSHIP": "experience",
    "INTERNSHIPS": "experience",
    "PROJECTS": "projects",
    "PERSONAL PROJECTS": "projects",
    "ACADEMIC PROJECTS": "projects",
    "EDUCATION": "education",
    "ACADEMIC BACKGROUND": "education",
    "EDUCATIONAL QUALIFICATIONS": "education",
    "QUALIFICATIONS": "education",
    "CERTIFICATIONS": "certifications",
    "ACHIEVEMENTS": "achievements",
}

# Known technical skills used to also detect skills mentioned in experience/projects
KNOWN_TECH_SKILLS = [
    "Python",
    "FastAPI",
    "Django",
    "Flask",
    "SQL",
    "PostgreSQL",
    "MySQL",
    "SQLite",
    "BigQuery",
    "MongoDB",
    "Redis",
    "Git",
    "GitHub Actions",
    "REST APIs",
    "Docker",
    "Kubernetes",
    "AWS",
    "Terraform",
    "CI/CD",
    "Linux",
    "Pytest",
    "Selenium",
    "Playwright",
    "Postman",
    "Jenkins",
    "JavaScript",
    "TypeScript",
    "React",
    "Next.js",
    "Node.js",
    "Express",
    "Java",
    "Spring Boot",
    "Go",
    "C++",
    "HTML5",
    "CSS3",
    "Tailwind CSS",
    "Kafka",
    "RabbitMQ",
    "Celery",
    "gRPC",
    "Pandas",
    "NumPy",
    "Scikit-learn",
    "PyTorch",
    "LangChain",
    "FAISS",
    "SQLAlchemy",
    "pypdf",
]

# Regex patterns for extracting contact details
EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_PATTERN = re.compile(
    r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?){1,2}\d{4,5}[\s.-]?\d{3,5}"
)

# Regex patterns for normalizing common REST API phrasing
REST_API_PATTERNS = re.compile(
    r"\b(?:restful\s+apis?|rest\s+apis?|rest\s+services?)\b", re.IGNORECASE
)


def format_candidate_name(file_path: Path) -> str:
    """
    Create a readable fallback candidate label from the PDF filename.
    Example: 'john_doe_resume.pdf' -> 'John Doe Resume'
    """
    clean_name = file_path.stem.replace("_", " ").replace("-", " ").strip()
    return clean_name.title() if clean_name else file_path.name


def extract_email(text: str) -> str | None:
    """Return the first email address found in the resume text, or None."""
    match = EMAIL_PATTERN.search(text)
    return match.group(0) if match else None


def extract_phone(text: str) -> str | None:
    """
    Return the first valid phone number (10-15 digits) found in the text,
    ignoring short number ranges such as years (e.g., '2021 - 2023').
    """
    for match in PHONE_PATTERN.finditer(text):
        candidate = match.group(0).strip()
        digits_only = re.sub(r"\D", "", candidate)
        if 10 <= len(digits_only) <= 15:
            return candidate
    return None


def extract_name(text: str) -> str | None:
    """
    Extract the candidate's name from the top lines of the resume.
    Checks the first few non-empty lines for a clean name line (no email/digits/headers).
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:4]:
        upper_line = line.upper().rstrip(":")
        if upper_line in SECTION_ALIASES or upper_line in {"RESUME", "CURRICULUM VITAE", "CV"}:
            continue
        if "@" in line or any(char.isdigit() for char in line) or "|" in line:
            continue
        words = line.split()
        if 1 <= len(words) <= 5 and all(re.match(r"^[A-Za-z.'-]+$", w) for w in words):
            return line
    return None


def split_into_sections(text: str) -> dict[str, list[str]]:
    """
    Group resume text lines into normalized section buckets
    (e.g., 'skills', 'experience', 'education').
    """
    sections: dict[str, list[str]] = {}
    current_section = "header"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        normalized_heading = re.sub(r"\s+", " ", line.upper().rstrip(":"))
        if normalized_heading in SECTION_ALIASES:
            current_section = SECTION_ALIASES[normalized_heading]
            sections.setdefault(current_section, [])
            continue

        sections.setdefault(current_section, []).append(line)

    return sections


def _add_unique_skill(skills: list[str], seen_lower: set[str], skill_text: str) -> None:
    """Add a skill to `skills` if not already present (case-insensitive)."""
    cleaned = skill_text.strip(" -•|.,;")
    if not cleaned:
        return
    key = cleaned.lower()
    if key not in seen_lower:
        seen_lower.add(key)
        skills.append(cleaned)


def extract_skills(text: str, sections: dict[str, list[str]]) -> list[str]:
    """
    Extract skills from the candidate's skills section(s) and also detect
    known technical skills mentioned anywhere in the resume text.
    """
    skills: list[str] = []
    seen_lower: set[str] = set()

    # 1. Parse explicit entries from any Skills / Core Competencies section
    for line in sections.get("skills", []):
        # Strip category prefixes like "Languages:" or "Culinary Operations:"
        if ":" in line:
            _, line_values = line.split(":", 1)
        else:
            line_values = line

        # Split by commas or pipes while keeping parenthetical notes clean
        parts = re.split(r"[,|]", line_values)
        for part in parts:
            cleaned = part.strip(" -•")
            if cleaned:
                _add_unique_skill(skills, seen_lower, cleaned)

    # 2. Detect canonical technical skills mentioned across the whole resume
    for tech_skill in KNOWN_TECH_SKILLS:
        if tech_skill == "REST APIs":
            if REST_API_PATTERNS.search(text):
                _add_unique_skill(skills, seen_lower, "REST APIs")
            continue

        # Escape special characters like '+' in 'C++' or '.' in 'Next.js'
        escaped = re.escape(tech_skill)
        pattern = re.compile(rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])", re.IGNORECASE)
        if pattern.search(text):
            _add_unique_skill(skills, seen_lower, tech_skill)

    return skills


def extract_structured_fields(text: str) -> dict:
    """
    Parse structured resume fields from raw extracted PDF text and report
    any missing fields in `missing_fields`.
    """
    sections = split_into_sections(text)

    name = extract_name(text)
    email = extract_email(text)
    phone = extract_phone(text)
    skills = extract_skills(text, sections)
    experience = "\n".join(sections.get("experience", [])).strip()
    education = "\n".join(sections.get("education", [])).strip()

    structured = {
        "name": name,
        "email": email,
        "phone": phone,
        "skills": skills,
        "experience": experience,
        "education": education,
    }

    # Explicitly record any empty or absent required field
    missing_fields = [
        field_name
        for field_name in REQUIRED_RESUME_FIELDS
        if not structured[field_name]
    ]
    structured["missing_fields"] = missing_fields
    return structured


def extract_text_from_pdf(pdf_path: Path) -> dict:
    """
    Extract raw text and structured resume fields from a single PDF file safely.

    Returns a dictionary containing:
        - candidate_name (str): Display name (extracted name or filename fallback)
        - file_name (str): Original PDF filename
        - file_path (str): Path to the PDF file
        - page_count (int): Number of pages found in the PDF
        - text (str): Extracted raw text
        - status (str): 'success', 'empty', or 'error'
        - message (str): Status details or error explanation
        - name, email, phone, skills, experience, education, missing_fields
    """
    result = {
        "candidate_name": format_candidate_name(pdf_path),
        "file_name": pdf_path.name,
        "file_path": str(pdf_path),
        "page_count": 0,
        "text": "",
        "status": "error",
        "message": "",
        "name": None,
        "email": None,
        "phone": None,
        "skills": [],
        "experience": "",
        "education": "",
        "missing_fields": list(REQUIRED_RESUME_FIELDS),
    }

    # Check if the file is completely empty (0 bytes) before reading
    try:
        if pdf_path.stat().st_size == 0:
            result["status"] = "empty"
            result["message"] = "The PDF file is 0 bytes (empty file)."
            return result
    except OSError as exc:
        result["message"] = f"Could not access file: {exc}"
        return result

    try:
        reader = PdfReader(str(pdf_path))

        # Handle password-protected / encrypted PDFs gracefully
        if reader.is_encrypted:
            try:
                decrypt_result = reader.decrypt("")
                if decrypt_result == 0:
                    result["message"] = "PDF is password-protected and cannot be read."
                    return result
            except Exception:
                result["message"] = "PDF is encrypted and could not be decrypted."
                return result

        result["page_count"] = len(reader.pages)

        if result["page_count"] == 0:
            result["status"] = "empty"
            result["message"] = "The PDF has 0 pages."
            return result

        # Extract text page by page
        pages_text = []
        for page_number, page in enumerate(reader.pages, start=1):
            try:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    pages_text.append(page_text.strip())
            except Exception as page_exc:
                print(
                    f"[Warning] Could not extract text from page {page_number} "
                    f"of '{pdf_path.name}': {page_exc}"
                )

        full_text = "\n\n".join(pages_text).strip()

        if not full_text:
            result["status"] = "empty"
            result["message"] = (
                "No extractable text found. The PDF may be blank or a scanned image."
            )
            return result

        # Populate raw text and structured candidate fields
        result["text"] = full_text
        structured = extract_structured_fields(full_text)
        result.update(structured)

        if structured["name"]:
            result["candidate_name"] = structured["name"]

        result["status"] = "success"
        result["message"] = f"Successfully extracted text from {result['page_count']} page(s)."
        return result

    except PdfReadError as exc:
        result["message"] = f"Unreadable or corrupted PDF: {exc}"
        return result
    except PermissionError:
        result["message"] = "Permission denied while trying to read the PDF."
        return result
    except Exception as exc:
        result["message"] = f"Unexpected error while reading PDF: {exc}"
        return result


def parse_resumes(resumes_folder: str | Path = "resumes") -> list[dict]:
    """
    Scan the given folder for all PDF resumes and extract text + structured fields.
    """
    folder_path = Path(resumes_folder)

    if not folder_path.exists():
        folder_path.mkdir(parents=True, exist_ok=True)
        print(
            f"[Info] Folder '{folder_path}' did not exist, so it was created. "
            "Please add PDF resumes to this folder and run the program again."
        )
        return []

    if not folder_path.is_dir():
        print(f"[Error] '{folder_path}' is not a valid directory.")
        return []

    pdf_files = sorted(
        file for file in folder_path.iterdir()
        if file.is_file() and file.suffix.lower() == ".pdf"
    )

    if not pdf_files:
        print(f"[Info] No PDF files found in '{folder_path}'.")
        return []

    parsed_resumes = []
    for pdf_file in pdf_files:
        parsed_data = extract_text_from_pdf(pdf_file)
        parsed_resumes.append(parsed_data)

    return parsed_resumes


def display_parsed_resumes(parsed_resumes: list[dict]) -> None:
    """
    Print the extracted structured fields and missing-field flags for each candidate.
    """
    if not parsed_resumes:
        print("No resumes to display.")
        return

    separator = "=" * 70
    sub_separator = "-" * 70

    for index, resume in enumerate(parsed_resumes, start=1):
        missing = ", ".join(resume["missing_fields"]) if resume["missing_fields"] else "None"
        skills_preview = ", ".join(resume["skills"]) if resume["skills"] else "None"

        print(separator)
        print(f"Candidate #{index}: {resume['candidate_name']} ({resume['file_name']})")
        print(f"Status        : {resume['status'].upper()} - {resume['message']}")
        print(f"Email         : {resume['email'] or 'MISSING'}")
        print(f"Phone         : {resume['phone'] or 'MISSING'}")
        print(f"Skills        : {skills_preview}")
        print(f"Missing Fields: {missing}")
        print(sub_separator)
        print("Experience:")
        print(resume["experience"] or "[MISSING]")
        print("\nEducation:")
        print(resume["education"] or "[MISSING]")
        print(separator + "\n")


if __name__ == "__main__":
    default_resumes_dir = Path(__file__).resolve().parent / "resumes"
    results = parse_resumes(default_resumes_dir)
    display_parsed_resumes(results)
