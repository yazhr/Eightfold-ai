from dataclasses import replace
import re
from typing import TypeVar

import phonenumbers

from src.models import Candidate


DEFAULT_PHONE_REGION = "US"
T = TypeVar("T")
_EMAIL_MARKDOWN_RE = re.compile(
    r"\[.*?\]\(\s*mailto:([^\)\s]+)\s*\)", re.IGNORECASE
)
_EMAIL_REGEX = re.compile(
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", re.IGNORECASE
)


class NormalizationService:
    """Normalize parsed Candidate objects without mutating the original object."""

    def normalize(self, candidate: Candidate) -> Candidate:
        """Return a normalized copy of the provided Candidate."""
        return replace(
            candidate,
            candidate_id=_normalize_optional_string(candidate.candidate_id) or "",
            full_name=_normalize_name(candidate.full_name) or "",
            emails=_normalize_emails(candidate.emails),
            phones=_normalize_phones(candidate.phones),
            location=_normalize_optional_string(candidate.location),
            links=_normalize_links(candidate.links),
            headline=_normalize_optional_string(candidate.headline),
            skills=_normalize_skills(candidate.skills),
        )


def normalize_candidate(candidate: Candidate) -> Candidate:
    """Normalize a Candidate using the default normalization service."""
    return NormalizationService().normalize(candidate)


def _normalize_emails(emails: list[str]) -> list[str]:
    normalized_emails: list[str] = []
    seen: set[str] = set()

    for email in emails:
        cleaned = _normalize_optional_string(email)
        if not cleaned:
            continue

        extracted = clean_email(cleaned)
        if not extracted:
            continue

        normalized_email = extracted.lower()
        if normalized_email in seen:
            continue

        seen.add(normalized_email)
        normalized_emails.append(normalized_email)

    return normalized_emails


def clean_email(value: str) -> str | None:
    value = value.strip()

    markdown_match = _EMAIL_MARKDOWN_RE.search(value)
    if markdown_match:
        value = markdown_match.group(1)
    elif "mailto:" in value.lower():
        mailto_match = re.search(r"mailto:\s*([^\s\)]+)", value, re.IGNORECASE)
        if mailto_match:
            value = mailto_match.group(1)

    link_match = re.search(r"\[.*?\]\(([^\s\)]+)\)", value)
    if link_match:
        value = link_match.group(1)

    value = value.strip()
    if value.startswith("<") and value.endswith(">"):
        value = value[1:-1].strip()

    email_match = _EMAIL_REGEX.search(value)
    if not email_match:
        return None

    email = email_match.group(0).lower()
    if not _is_plausible_email(email):
        return None

    return email


def _is_plausible_email(value: str) -> bool:
    if "@" not in value:
        return False

    local_part, domain = value.rsplit("@", 1)
    if len(local_part) < 2:
        return False
    if local_part.isdigit():
        return False
    if ".." in value:
        return False

    domain_parts = domain.split('.')
    if len(domain_parts) < 2 or any(not part or part.isdigit() for part in domain_parts):
        return False

    return True


def _normalize_phones(phones: list[str]) -> list[str]:
    normalized_phones = []

    for phone in phones:
        normalized_phone = _normalize_phone(phone)
        if normalized_phone:
            normalized_phones.append(normalized_phone)

    return _deduplicate_preserving_order(normalized_phones)


def _normalize_phone(phone: str) -> str:
    cleaned_phone = _normalize_optional_string(phone)
    if not cleaned_phone:
        return ""

    digits = re.sub(r"[^\d+]", "", cleaned_phone)
    if not digits:
        return ""

    if digits.startswith("+"):
        return _format_e164_phone(digits, None)

    normalized_phone = _format_e164_phone(digits, DEFAULT_PHONE_REGION)
    if normalized_phone:
        return normalized_phone

    fallback_region = "IN" if DEFAULT_PHONE_REGION == "US" else "US"
    return _format_e164_phone(digits, fallback_region)


def _format_e164_phone(phone: str, region: str | None) -> str:
    try:
        parsed_phone = phonenumbers.parse(phone, region)
    except phonenumbers.NumberParseException:
        return ""

    if not phonenumbers.is_valid_number(parsed_phone):
        return ""

    return phonenumbers.format_number(
        parsed_phone, phonenumbers.PhoneNumberFormat.E164
    )


def _normalize_skills(skills: list[str]) -> list[str]:
    normalized_skills: list[str] = []
    seen: set[str] = set()

    for skill in skills:
        cleaned = _normalize_optional_string(skill)
        if not cleaned:
            continue

        normalized_skill = _normalize_skill(cleaned)
        normalized_key = normalized_skill.casefold()

        if normalized_key in seen:
            continue

        seen.add(normalized_key)
        normalized_skills.append(normalized_skill)

    return normalized_skills


_SKILL_ACRONYM_MAP = {
    "fastapi": "FastAPI",
    "graphql": "GraphQL",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "aws": "AWS",
    "gcp": "GCP",
    "ml": "ML",
    "ai": "AI",
    "javascript": "Javascript",
}


def _normalize_skill(value: str) -> str:
    parts = value.split()
    normalized_parts: list[str] = []
    for part in parts:
        normalized_part = _SKILL_ACRONYM_MAP.get(part.lower())
        if normalized_part:
            normalized_parts.append(normalized_part)
            continue

        if part.isupper() and len(part) > 1:
            normalized_parts.append(part)
        elif any(char.isupper() for char in part[1:]):
            normalized_parts.append(part)
        else:
            normalized_parts.append(part.capitalize())
    return " ".join(normalized_parts)


def _normalize_name(value: str | None) -> str | None:
    cleaned = _normalize_optional_string(value)
    if not cleaned:
        return None

    parts = cleaned.split()
    normalized_parts: list[str] = []
    for part in parts:
        if part.isupper() and len(part) > 1:
            normalized_parts.append(part)
        elif any(char.isupper() for char in part[1:]):
            normalized_parts.append(part)
        else:
            normalized_parts.append(part.capitalize())
    return " ".join(normalized_parts)


def _normalize_links(links: dict[str, str]) -> dict[str, str]:
    normalized_links: dict[str, str] = {}

    for key, value in links.items():
        normalized_key = _normalize_optional_string(key)
        normalized_value = _normalize_optional_string(value)
        if normalized_key and normalized_value:
            normalized_links[normalized_key] = normalized_value

    return normalized_links


def _normalize_optional_string(value: str | None) -> str | None:
    if value is None:
        return None

    normalized = re.sub(r"\s+", " ", value.strip())
    return normalized if normalized else None


def _deduplicate_preserving_order(values: list[T]) -> list[T]:
    deduplicated: list[T] = []
    seen: set[T] = set()

    for value in values:
        if value in seen:
            continue

        seen.add(value)
        deduplicated.append(value)

    return deduplicated
