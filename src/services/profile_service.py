import json
from typing import Any

from src.models import Candidate
from src.services.merge_service import merge_candidates
from src.services.normalization_service import normalize_candidate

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


class ProfileValidationError(ValueError):
    """Raised when a candidate profile cannot be normalized into valid JSON."""


def build_candidate_profile(source_candidates: Candidate | dict[str, Candidate]) -> dict[str, Any]:
    if isinstance(source_candidates, Candidate):
        merged = normalize_candidate(source_candidates)
        profile = _build_profile_from_candidate(merged)
        return profile

    merged = merge_candidates(source_candidates)
    profile = _build_profile_from_candidate(merged)
    return profile


def build_candidate_json(source_candidates: Candidate | dict[str, Candidate], indent: int = 2) -> str:
    profile = build_candidate_profile(source_candidates)
    try:
        return json.dumps(profile, ensure_ascii=False, indent=indent)
    except (TypeError, ValueError) as exc:
        raise ProfileValidationError("Final output is not valid JSON.") from exc


def _build_profile_from_candidate(candidate: Candidate) -> dict[str, Any]:
    source_level_confidence = _extract_source_confidence(candidate.confidence_score)
    if not source_level_confidence:
        source_level_confidence = _build_confidence_score_from_provenance(
            candidate.provenance or {}
        )

    confidence_score = {
        "csv": float(source_level_confidence.get("csv", 0.0)),
        "resume": float(source_level_confidence.get("resume", 0.0)),
        "github": float(source_level_confidence.get("github", 0.0)),
    }

    overall_confidence = (
        candidate.overall_confidence
        if candidate.overall_confidence
        else round(_compute_overall_confidence_from_provenance(candidate.provenance or {}), 3)
    )

    profile = {
        "candidate_id": candidate.candidate_id or "",
        "full_name": candidate.full_name or "",
        "emails": candidate.emails or [],
        "phone": candidate.phones[0] if candidate.phones else "",
        "location": candidate.location or "",
        "skills": candidate.skills or [],
        "experience": candidate.experience or [],
        "education": candidate.education or [],
        "provenance": candidate.provenance or {},
        "confidence_score": confidence_score,
        "csvConfidence": confidence_score["csv"],
        "resumeConfidence": confidence_score["resume"],
        "githubConfidence": confidence_score["github"],
        "overall_confidence": overall_confidence,
        "overallConfidence": overall_confidence,
    }

    _validate_profile(profile)
    profile["analysis"] = _build_analysis(profile)
    return profile


def _build_analysis(profile: dict[str, Any]) -> dict[str, Any]:
    missing_fields: list[str] = []
    issues: list[str] = []

    if not profile.get("full_name"):
        missing_fields.append("full name")
    if not profile.get("phone"):
        missing_fields.append("mobile number")
    if not profile.get("emails"):
        missing_fields.append("email")
    if not profile.get("skills"):
        missing_fields.append("skills")
    if not profile.get("location"):
        missing_fields.append("location")

    if not profile.get("phone"):
        issues.append("Mobile number is missing, so the candidate may need a manual follow-up.")
    if not profile.get("emails"):
        issues.append("No email address was detected from the uploaded sources.")
    if not profile.get("skills"):
        issues.append("No skills were detected, so the profile may look incomplete.")
    if not profile.get("full_name"):
        issues.append("Full name is missing, so the identity is still unclear.")
    if profile.get("overall_confidence", 0.0) < 0.7:
        issues.append("Confidence is low because the evidence provided was limited.")

    overall_confidence = float(profile.get("overall_confidence", 0.0) or 0.0)
    if len(missing_fields) >= 3 or overall_confidence < 0.5:
        confidence_level = "Low"
    elif len(missing_fields) >= 2 or overall_confidence < 0.8:
        confidence_level = "Medium"
    else:
        confidence_level = "High"

    sources_used: list[str] = []
    provenance = profile.get("provenance", {})
    if isinstance(provenance, dict):
        seen_sources: list[str] = []
        for value in provenance.values():
            if isinstance(value, str):
                value = [value]

            if isinstance(value, list):
                for source in value:
                    if isinstance(source, str):
                        canonical = _canonical_source(source)
                        if canonical in {"csv", "resume", "github"} and canonical not in seen_sources:
                            seen_sources.append(canonical)
        sources_used = seen_sources

    summary = (
        "The profile is mostly usable, but a few details still need review."
        if issues
        else "The profile looks complete and consistent across the available sources."
    )

    return {
        "confidence_level": confidence_level,
        "summary": summary,
        "issues": issues,
        "missing_fields": missing_fields,
        "sources_used": sources_used,
    }


def _has_source_level_confidence(confidence_score: dict[str, Any]) -> bool:
    if not isinstance(confidence_score, dict):
        return False

    return any(
        isinstance(confidence_score.get(source), (int, float))
        for source in SOURCE_CONFIDENCE
    )


def _build_confidence_score_from_provenance(provenance: dict[str, Any]) -> dict[str, float]:
    confidence: dict[str, float] = {}
    sources: set[str] = set()

    for value in provenance.values():
        if isinstance(value, str):
            sources.add(value)
        elif isinstance(value, list):
            for source in value:
                if isinstance(source, str):
                    sources.add(source)

    for source in sources:
        if source == "source":
            continue
        source = _canonical_source(source)
        if source in SOURCE_CONFIDENCE and source not in confidence:
            confidence[source] = SOURCE_CONFIDENCE[source]

    return confidence


def _extract_source_confidence(confidence_score: dict[str, Any] | None) -> dict[str, float]:
    if not isinstance(confidence_score, dict):
        return {}

    result: dict[str, float] = {}
    for source in SOURCE_CONFIDENCE:
        value = confidence_score.get(source)
        if isinstance(value, (int, float)):
            result[source] = float(value)
    return result


def _compute_overall_confidence_from_provenance(provenance: dict[str, Any]) -> float:
    sources: set[str] = set()

    for value in provenance.values():
        if isinstance(value, str):
            sources.add(value)
        elif isinstance(value, list):
            for source in value:
                if isinstance(source, str):
                    sources.add(source)

    if not sources:
        return 0.0

    values = [
        SOURCE_CONFIDENCE[_canonical_source(source)]
        for source in sources
        if _canonical_source(source) in SOURCE_CONFIDENCE
    ]

    return sum(values) / len(values) if values else 0.0


def _validate_profile(profile: dict[str, Any]) -> None:
    if not isinstance(profile["candidate_id"], str):
        raise ProfileValidationError("candidate_id must be a string.")

    if not isinstance(profile["full_name"], str):
        raise ProfileValidationError("full_name must be a string.")

    if not isinstance(profile["emails"], list):
        raise ProfileValidationError("emails must be a list.")

    if not isinstance(profile["phone"], str):
        raise ProfileValidationError("phone must be a string.")

    if not isinstance(profile["skills"], list):
        raise ProfileValidationError("skills must be a list.")

    if not isinstance(profile["provenance"], dict):
        raise ProfileValidationError("provenance must be a dict.")

    if not isinstance(profile["confidence_score"], dict):
        raise ProfileValidationError("confidence_score must be a dict.")

    if not isinstance(profile["overall_confidence"], float):
        raise ProfileValidationError("overall_confidence must be a float.")

    for email in profile["emails"]:
        if not isinstance(email, str) or not email:
            raise ProfileValidationError("Each email must be a non-empty string.")

    for skill in profile["skills"]:
        if not isinstance(skill, str) or not skill:
            raise ProfileValidationError("Each skill must be a non-empty string.")

    for score in profile["confidence_score"].values():
        if not isinstance(score, float):
            raise ProfileValidationError("Each confidence score must be a float.")
