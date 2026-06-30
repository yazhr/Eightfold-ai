import json
from pathlib import Path
from typing import Any

from src.models import Candidate
from src.parsers import (
    parse_github_profile,
    parse_recruiter_csv,
    parse_recruiter_csv_rows,
    parse_resume_text,
)
from src.services.profile_service import build_candidate_profile


def build_candidate_profile_from_sources(
    recruiter_csv_path: str | Path | None = None,
    recruiter_csv_rows: list[dict[str, str]] | None = None,
    resume_text: str | None = None,
    github_username_or_url: str | None = None,
) -> dict[str, Any]:
    """Build the final profile from one or more candidate sources."""
    if recruiter_csv_path is not None and recruiter_csv_rows is not None:
        raise ValueError(
            "Provide only one of recruiter_csv_path or recruiter_csv_rows."
        )

    source_candidates: dict[str, Candidate] = {}

    if recruiter_csv_path is not None:
        source_candidates["recruiter_csv"] = parse_recruiter_csv(recruiter_csv_path)

    if recruiter_csv_rows is not None:
        source_candidates["recruiter_csv"] = parse_recruiter_csv_rows(
            recruiter_csv_rows
        )

    if resume_text is not None:
        source_candidates["resume"] = parse_resume_text(resume_text)

    if github_username_or_url is not None:
        source_candidates["github"] = parse_github_profile(github_username_or_url)

    if not source_candidates:
        raise ValueError("At least one candidate source must be provided.")

    return build_candidate_profile(source_candidates)


def build_candidate_json_from_sources(
    recruiter_csv_path: str | Path | None = None,
    recruiter_csv_rows: list[dict[str, str]] | None = None,
    resume_text: str | None = None,
    github_username_or_url: str | None = None,
    indent: int = 2,
) -> str:
    profile = build_candidate_profile_from_sources(
        recruiter_csv_path=recruiter_csv_path,
        recruiter_csv_rows=recruiter_csv_rows,
        resume_text=resume_text,
        github_username_or_url=github_username_or_url,
    )
    return json.dumps(profile, ensure_ascii=False, indent=indent)
