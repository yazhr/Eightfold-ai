from src.models import Candidate
from src.services import NormalizationService


class Normalizer:
    """Backward-compatible wrapper around the normalization service."""

    def __init__(self, service: NormalizationService | None = None) -> None:
        self._service = service or NormalizationService()

    def normalize(self, candidate: Candidate) -> Candidate:
        """Return a normalized copy of the provided Candidate."""
        return self._service.normalize(candidate)
