from dataclasses import replace
from typing import Any

from src.models import Candidate
from src.services.normalization_service import normalize_candidate


SOURCE_PRIORITY = ["csv", "resume", "github"]
SOURCE_CONFIDENCE = {
    "csv": 0.9,
    "resume": 0.8,
    "github": 0.7,
}
SOURCE_ALIASES = {
    "recruiter_csv": "csv",
    "csv": "csv",
    "resume": "resume",
    "github": "github",
}


def _canonical_source(source: str) -> str:
    return SOURCE_ALIASES.get(source, source)


def merge_candidates(source_candidates: dict[str, Candidate]) -> Candidate:
    normalized_candidates: dict[str, Candidate] = {}
    for source, candidate in source_candidates.items():
        if candidate is None:
            continue

        canonical_source = _canonical_source(source)
        normalized_candidates[canonical_source] = normalize_candidate(candidate)

    merged = Candidate()
    merged_candidate_id = (
        _select_first_source_field(normalized_candidates, "candidate_id")
        or _select_github_candidate_id(normalized_candidates)
        or "UNKNOWN"
    )
    merged.full_name = _select_first_source_field(normalized_candidates, "full_name")
    merged.location = _select_first_source_field(normalized_candidates, "location")
    merged.emails = _merge_lists_by_priority(
        normalized_candidates, "emails", list
    )
    merged.phones = _select_first_source_list_field(
        normalized_candidates, "phones"
    )
    merged.skills = _merge_lists_by_priority(
        normalized_candidates, "skills", list, sources=reversed(SOURCE_PRIORITY)
    )
    # Clean up skills: remove empty strings and string representation of lists
    merged.skills = [
        skill.strip() for skill in merged.skills 
        if isinstance(skill, str) and skill.strip() and skill.strip() != "[]"
    ]
    merged.experience = _merge_lists_by_priority(
        normalized_candidates, "experience", list, dedupe=False
    )
    merged.education = _merge_lists_by_priority(
        normalized_candidates, "education", list, dedupe=False
    )
    merged.provenance = _build_provenance(normalized_candidates)
    merged.confidence_score = _build_confidence_score(merged.provenance)
    merged.overall_confidence = _compute_overall_confidence(normalized_candidates, merged.provenance)

    merged.candidate_id = merged_candidate_id or ""
    if merged.location is None:
        merged.location = ""
    if merged.emails is None:
        merged.emails = []
    if merged.phones is None:
        merged.phones = []
    if merged.skills is None:
        merged.skills = []
    if merged.experience is None:
        merged.experience = []
    if merged.education is None:
        merged.education = []

    return merged


def _select_first_source_field(
    normalized_candidates: dict[str, Candidate], field_name: str
) -> str:
    for source in SOURCE_PRIORITY:
        candidate = normalized_candidates.get(source)
        if not candidate:
            continue

        value = getattr(candidate, field_name, None)
        if isinstance(value, str) and value.strip():
            return value

    return ""


def _select_github_candidate_id(
    normalized_candidates: dict[str, Candidate]
) -> str:
    github_candidate = normalized_candidates.get("github")
    if not github_candidate:
        return ""

    return github_candidate.candidate_id or ""


def _select_first_source_list_field(
    normalized_candidates: dict[str, Candidate], field_name: str
) -> list[str]:
    """Select the first non-empty list from priority sources."""
    for source in SOURCE_PRIORITY:
        candidate = normalized_candidates.get(source)
        if not candidate:
            continue

        values = getattr(candidate, field_name, None)
        if isinstance(values, list) and values:
            return values

    return []


def _merge_lists_by_priority(
    normalized_candidates: dict[str, Candidate],
    field_name: str,
    expected_type: Any,
    sources: list[str] | tuple[str, ...] = SOURCE_PRIORITY,
    dedupe: bool = True,
) -> list[Any]:
    merged: list[Any] = []
    seen: set[Any] = set()

    for source in sources:
        candidate = normalized_candidates.get(source)
        if not candidate:
            continue

        values = getattr(candidate, field_name, [])
        if not isinstance(values, list):
            continue

        for value in values:
            if dedupe:
                try:
                    if value in seen:
                        continue
                except TypeError:
                    pass

            merged.append(value)
            if dedupe:
                try:
                    seen.add(value)
                except TypeError:
                    pass

    return merged


def _build_provenance(normalized_candidates: dict[str, Candidate]) -> dict[str, Any]:
    provenance: dict[str, Any] = {}

    candidate_id_source = _select_source_for_field(normalized_candidates, "candidate_id")
    if candidate_id_source:
        provenance["candidate_id"] = [candidate_id_source]

    full_name_source = _select_source_for_field(normalized_candidates, "full_name")
    if full_name_source:
        provenance["full_name"] = [full_name_source]

    emails = _select_first_source_list_field(normalized_candidates, "emails")
    if emails:
        provenance["emails"] = _sources_for_field(normalized_candidates, "emails")

    phones = _select_first_source_list_field(normalized_candidates, "phones")
    if phones:
        phone_source = _select_source_for_field(normalized_candidates, "phones")
        if phone_source:
            provenance["phone"] = [phone_source]

    skills = _merge_lists_by_priority(normalized_candidates, "skills", list)
    if skills:
        provenance["skills"] = _sources_for_field(normalized_candidates, "skills")

    experience = _merge_lists_by_priority(
        normalized_candidates, "experience", list, dedupe=False
    )
    if experience:
        provenance["experience"] = _sources_for_field(
            normalized_candidates, "experience"
        )

    education = _merge_lists_by_priority(
        normalized_candidates, "education", list, dedupe=False
    )
    if education:
        provenance["education"] = _sources_for_field(
            normalized_candidates, "education"
        )

    location_source = _select_source_for_field(normalized_candidates, "location")
    if location_source:
        provenance["location"] = [location_source]

    return provenance


def _sources_for_field(
    normalized_candidates: dict[str, Candidate], field_name: str
) -> list[str]:
    return [
        source
        for source in SOURCE_PRIORITY
        if normalized_candidates.get(source)
        and getattr(normalized_candidates[source], field_name, None)
    ]


def _select_source_for_field(
    normalized_candidates: dict[str, Candidate], field_name: str
) -> str:
    for source in SOURCE_PRIORITY:
        candidate = normalized_candidates.get(source)
        if not candidate:
            continue

        value = getattr(candidate, field_name, None)
        if isinstance(value, list) and value:
            return source
        if isinstance(value, str) and value.strip():
            return source

    return ""


def _build_confidence_score(provenance: dict[str, Any]) -> dict[str, float]:
    confidence: dict[str, float] = {}

    for field, sources in provenance.items():
        if isinstance(sources, str):
            sources = [sources]
        if not isinstance(sources, list):
            continue

        source_confidences = [
            SOURCE_CONFIDENCE[source]
            for source in sources
            if source in SOURCE_CONFIDENCE
        ]
        if not source_confidences:
            continue

        confidence[field] = round(sum(source_confidences) / len(source_confidences), 3)

    return confidence


def _compute_overall_confidence(
    normalized_candidates: dict[str, Candidate], provenance: dict[str, Any]
) -> float:
    field_confidences = _build_confidence_score(provenance)
    if not field_confidences:
        return 0.0

    relevant_fields = {
        "full_name",
        "emails",
        "phone",
        "skills",
        "experience",
        "education",
    }
    relevant_values = [
        value
        for field, value in field_confidences.items()
        if field in relevant_fields
    ]

    if not relevant_values:
        return 0.0

    return round(sum(relevant_values) / len(relevant_values), 3)
