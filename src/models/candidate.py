from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Candidate:
    """Canonical candidate model used throughout the transformation pipeline."""

    candidate_id: str = ""
    full_name: str = ""
    emails: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)
    location: str | None = None
    links: dict[str, str] = field(default_factory=dict)
    headline: str | None = None
    years_experience: float | None = None
    skills: list[str] = field(default_factory=list)
    experience: list[dict[str, Any]] = field(default_factory=list)
    education: list[dict[str, Any]] = field(default_factory=list)
    provenance: dict[str, Any] = field(default_factory=dict)
    confidence_score: dict[str, float] = field(default_factory=dict)
    overall_confidence: float = 0.0
