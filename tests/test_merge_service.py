import unittest

from src.models import Candidate
from src.services import merge_candidates


class TestMergeService(unittest.TestCase):
    def test_merge_candidates_prioritizes_csv_over_resume_and_github(self) -> None:
        source_candidates = {
            "github": Candidate(
                candidate_id="G001",
                full_name="GitHub User",
                emails=["user@github.com"],
                phones=["+91 98765 43210"],
                skills=["python", "java"],
                provenance={"source": "github"},
            ),
            "resume": Candidate(
                candidate_id="R001",
                full_name="Resume User",
                emails=["user@resume.com"],
                phones=["9876543210"],
                skills=["Python", "JavaScript"],
                provenance={"source": "resume"},
            ),
            "recruiter_csv": Candidate(
                candidate_id="C001",
                full_name="CSV User",
                emails=["user@csv.com"],
                phones=["9876543210"],
                skills=["python"],
                provenance={"source": "recruiter_csv"},
            ),
        }

        merged = merge_candidates(source_candidates)

        self.assertEqual(merged.candidate_id, "C001")
        self.assertEqual(merged.full_name, "CSV User")
        self.assertEqual(merged.emails, ["user@csv.com", "user@resume.com", "user@github.com"])
        self.assertEqual(merged.phones, ["+919876543210"])
        self.assertEqual(merged.skills, ["Python", "Java", "Javascript"])
        self.assertEqual(merged.provenance["full_name"], ["csv"])
        self.assertEqual(merged.provenance["phone"], ["csv"])
        self.assertEqual(merged.provenance["skills"], ["csv", "resume", "github"])
        self.assertEqual(merged.confidence_score["full_name"], 0.9)
        self.assertEqual(merged.confidence_score["phone"], 0.9)
        self.assertEqual(merged.confidence_score["skills"], 0.8)
        self.assertAlmostEqual(merged.overall_confidence, 0.85, places=3)


if __name__ == "__main__":
    unittest.main()
