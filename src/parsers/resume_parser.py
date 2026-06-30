import re
from typing import Any

from src.models import Candidate

_EMAIL_REGEX = re.compile(
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", re.IGNORECASE
)
_PHONE_REGEX = re.compile(r"\+?\d[\d\-\.\s\(\)]{6,}\d")
_ID_REGEX = re.compile(
    r"^(?:Candidate ID|ID)\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE
)
_NAME_PREFIX_REGEX = re.compile(
    r"^(?:Name|Candidate Name)\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE
)
_LOCATION_REGEX = re.compile(
    r"^Location\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE
)
_HEADLINE_REGEX = re.compile(
    r"^(?:Headline|Title|Summary)\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE
)
_SKILLS_SECTION_REGEX = re.compile(
    r"^Skills\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE
)
_SKILL_KEYWORDS = [
    "python",
    "java",
    "javascript",
    "fastapi",
    "docker",
    "kubernetes",
    "aws",
    "gcp",
    "azure",
    "ml",
    "ai",
    "sql",
    "react",
    "node",
    "django",
    "flask",
    "spring",
    "terraform",
    "data science",
    "machine learning",
]


class ResumeParserError(ValueError):
    """Raised when the provided resume text cannot be parsed."""


def parse_resume_text(text: str) -> Candidate:
    """Parse unstructured resume text into a canonical Candidate object."""
    if not isinstance(text, str) or not text.strip():
        raise ResumeParserError("Resume text must be a non-empty string.")

    text = text.strip()
    return Candidate(
        candidate_id=_extract_candidate_id(text) or "",
        full_name=_extract_full_name(text),
        emails=_extract_emails(text),
        phones=_extract_phones(text),
        location=_extract_section_value(text, _LOCATION_REGEX),
        headline=_extract_section_value(text, _HEADLINE_REGEX),
        skills=_extract_skills(text),
        experience=_extract_experience(text),
        provenance={"source": "resume"},
    )


def _extract_full_name(text: str) -> str:
    explicit_match = _NAME_PREFIX_REGEX.search(text)
    if explicit_match:
        return explicit_match.group(1).strip()

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:5]:
        if ":" in line:
            continue
        parts = line.split()
        if len(parts) >= 2 and len(line) < 80:
            return line

    return ""


def _extract_section_value(text: str, pattern: re.Pattern[str]) -> str | None:
    match = pattern.search(text)
    if not match:
        return None

    return match.group(1).strip()


def _extract_emails(text: str) -> list[str]:
    found = _EMAIL_REGEX.findall(text)
    return [email.lower() for email in dict.fromkeys(found)]


def _extract_phones(text: str) -> list[str]:
    phones: list[str] = []
    seen: set[str] = set()

    for match in _PHONE_REGEX.finditer(text):
        raw_phone = match.group(0)
        cleaned_phone = re.sub(r"[^\d+]+", "", raw_phone)
        if not cleaned_phone or cleaned_phone in seen:
            continue

        seen.add(cleaned_phone)
        phones.append(cleaned_phone)

    return phones


def _extract_skills(text: str) -> list[str]:
    skills: list[str] = []
    seen: set[str] = set()

    section = _extract_section_value(text, _SKILLS_SECTION_REGEX)
    if section:
        for candidate in re.split(r"[;,\n]", section):
            normalized = _normalize_skill_name(candidate)
            if normalized and normalized.casefold() not in seen:
                seen.add(normalized.casefold())
                skills.append(normalized)

    for keyword in _SKILL_KEYWORDS:
        pattern = rf"\b{re.escape(keyword)}\b"
        if re.search(pattern, text, re.IGNORECASE):
            normalized = _normalize_skill_name(keyword)
            if normalized and normalized.casefold() not in seen:
                seen.add(normalized.casefold())
                skills.append(normalized)

    return skills


_EXPERIENCE_SECTION_REGEX = re.compile(
    r"^(?:work experience|professional experience|employment history|experience)\s*[:\-]?\s*$",
    re.IGNORECASE | re.MULTILINE,
)

_EXPERIENCE_SECTION_END_REGEX = re.compile(
    r"^(?:education|skills|projects|certifications|summary|contact|languages)\s*[:\-]?\s*$",
    re.IGNORECASE | re.MULTILINE,
)


def _extract_experience(text: str) -> list[dict[str, str]]:
    lines = [line.rstrip() for line in text.splitlines()]
    experience_lines: list[str] = []

    for index, line in enumerate(lines):
        if _EXPERIENCE_SECTION_REGEX.match(line.strip()):
            for next_line in lines[index + 1:]:
                trimmed = next_line.strip()
                if _EXPERIENCE_SECTION_END_REGEX.match(trimmed):
                    break
                if trimmed:
                    experience_lines.append(trimmed)
            break

    experiences: list[dict[str, str]] = []
    for line in experience_lines:
        parsed = _parse_experience_line(line)
        if parsed:
            experiences.append(parsed)

    return experiences


def _parse_experience_line(line: str) -> dict[str, str] | None:
    original = line.strip()
    if not original:
        return None

    separators = [" at ", " | ", " - ", ", "]
    for separator in separators:
        if separator in original:
            parts = [part.strip() for part in original.split(separator, 1)]
            if len(parts) == 2 and parts[0] and parts[1]:
                return {"title": parts[0], "company": parts[1], "source": "resume"}

    return {"title": original, "source": "resume"}


def _extract_candidate_id(text: str) -> str:
    match = _ID_REGEX.search(text)
    if not match:
        return ""

    return match.group(1).strip()


def _normalize_skill_name(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        return ""

    # Remove wrapping quotes, brackets, and extra punctuation.
    cleaned = cleaned.strip("[]\"' ")
    cleaned = cleaned.strip()
    if not cleaned:
        return ""

    if cleaned.lower() == "fastapi":
        return "FastAPI"
    if cleaned.lower() == "c++":
        return "C++"
    if cleaned.lower() == "c#":
        return "C#"
    if cleaned.lower() == "sql":
        return "SQL"
    if cleaned.lower() == "ml":
        return "ML"
    if cleaned.lower() == "ai":
        return "AI"

    return " ".join(part.capitalize() for part in cleaned.split())
