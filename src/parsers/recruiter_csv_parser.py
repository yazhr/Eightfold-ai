import csv
import re
from pathlib import Path
from typing import TextIO

from src.models import Candidate


RECRUITER_CSV_COLUMNS = ("name", "email", "phone", "company", "title")
COLUMN_ALIASES = {
    "name": ["name", "full name", "full_name"],
    "email": ["email", "email address", "email_address"],
    "phone": ["phone", "phone number", "phone_number"],
    "company": ["company", "organization", "employer"],
    "title": ["title", "role", "designation", "job title"],
}


class RecruiterCsvParserError(ValueError):
    """Raised when a recruiter CSV file cannot be parsed."""


def parse_recruiter_csv(file_path: str | Path) -> Candidate:
    """Parse a recruiter CSV file into a canonical Candidate object."""
    path = Path(file_path)

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
            return _parse_recruiter_csv_file(csv_file, path)
    except OSError as exc:
        raise RecruiterCsvParserError(f"Unable to read CSV file: {path}") from exc


def _parse_recruiter_csv_file(csv_file: TextIO, source_path: Path) -> Candidate:
    try:
        reader = csv.DictReader(csv_file, strict=True)

        if reader.fieldnames is None:
            raise RecruiterCsvParserError("CSV file is empty.")

        normalized_fieldnames = [
            _normalize_header(name) for name in (reader.fieldnames or [])
        ]
        if not _has_any_required_columns(normalized_fieldnames):
            raise RecruiterCsvParserError(
                "CSV file is missing required columns: name/email/phone/company/title."
            )

        for row_number, row in enumerate(reader, start=2):
            if None in row:
                raise RecruiterCsvParserError(
                    f"CSV row {row_number} has more values than headers."
                )

            if _is_blank_row(row):
                continue

            return _candidate_from_row(row, source_path, row_number)
    except csv.Error as exc:
        raise RecruiterCsvParserError("Invalid recruiter CSV format.") from exc

    raise RecruiterCsvParserError("CSV file does not contain candidate data.")


def _candidate_from_row(
    row: dict[str, str | None], source_path: Path, row_number: int
) -> Candidate:
    name = _clean_cell(_first_present_value(row, "name"))
    email = _clean_cell(_first_present_value(row, "email"))
    phone = _clean_cell(_first_present_value(row, "phone"))
    company = _clean_cell(_first_present_value(row, "company"))
    title = _clean_cell(_first_present_value(row, "title"))
    skills = _extract_skills(row)

    experience = []
    if company or title:
        experience.append(
            {
                "company": company,
                "title": title,
            }
        )

    return Candidate(
        full_name=name,
        emails=[email] if email else [],
        phones=[phone] if phone else [],
        headline=title or None,
        skills=skills,
        experience=experience,
        provenance={
            "source": "recruiter_csv",
            "source_file": str(source_path),
            "row_number": row_number,
            "columns": list(RECRUITER_CSV_COLUMNS),
        },
    )


def parse_recruiter_csv_rows(rows: list[dict[str, str]]) -> Candidate:
    """Parse recruiter CSV rows into a canonical Candidate object."""
    if not rows:
        raise RecruiterCsvParserError("Recruiter CSV rows must contain at least one record.")

    first_row = rows[0]
    return _candidate_from_row(first_row, Path("<in-memory>") , 1)


def _clean_cell(value: str | None) -> str:
    if value is None:
        return ""

    return value.strip()


def _normalize_header(value: str | None) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", value.strip()).lower()


def _has_any_required_columns(fieldnames: list[str]) -> bool:
    required_fields = ["name", "email", "phone"]
    return all(
        any(alias in fieldnames for alias in COLUMN_ALIASES[field_name])
        for field_name in required_fields
    )


def _first_present_value(row: dict[str, str | None], field_name: str) -> str | None:
    for key, value in row.items():
        if _normalize_header(key) in COLUMN_ALIASES[field_name]:
            if value is not None and str(value).strip():
                return str(value).strip()
    return None


def _extract_skills(row: dict[str, str | None]) -> list[str]:
    for key, value in row.items():
        if _normalize_header(key) == "skills":
            if value is None:
                return []
            parts = [part.strip() for part in re.split(r"[;,]", str(value)) if part.strip()]
            return [_normalize_skill_string(part) for part in parts if _normalize_skill_string(part)]
    return []


def _normalize_skill_string(value: str) -> str:
    cleaned = value.strip().strip("[]\"' ")
    return cleaned


def _is_blank_row(row: dict[str, str | None]) -> bool:
    for field_name in RECRUITER_CSV_COLUMNS:
        if _first_present_value(row, field_name):
            return False
    return True
