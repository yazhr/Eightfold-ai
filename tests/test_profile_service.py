import unittest

from src.models import Candidate
from src.services import build_candidate_profile, build_candidate_json, ProfileValidationError


class TestProfileService(unittest.TestCase):
    def test_build_candidate_profile_normalizes_email_markdown_and_skills(self) -> None:
        candidate = Candidate(
            candidate_id="  C001  ",
            full_name="  Jane   Doe  ",
            emails=["[email@gmail.com](mailto:email@gmail.com)", " JANE@Example.COM "],
            phones=[" 9876543210 "],
            skills=["Python", " python ", "PYTHON", "Java"],
            provenance={"source": "recruiter_csv"},
        )

        profile = build_candidate_profile(candidate)

        self.assertEqual(profile["candidate_id"], "C001")
        self.assertEqual(profile["full_name"], "Jane Doe")
        self.assertEqual(profile["emails"], ["email@gmail.com", "jane@example.com"])
        self.assertEqual(profile["phone"], "+919876543210")
        self.assertEqual(profile["skills"], ["Python", "Java"])
        self.assertEqual(profile["confidence_score"], {"csv": 0.9})
        self.assertEqual(profile["provenance"], {"source": "recruiter_csv"})

    def test_build_candidate_json_returns_valid_json_string(self) -> None:
        candidate = Candidate(
            candidate_id="C002",
            full_name="Jane Doe",
            emails=["jane@example.com"],
            phones=["9876543210"],
            skills=["Python"],
            provenance={"source": "github"},
        )

        json_output = build_candidate_json(candidate)

        self.assertIn('"candidate_id": "C002"', json_output)
        self.assertIn('"confidence_score": {', json_output)
        self.assertIn('"github": 0.7', json_output)

    def test_build_candidate_profile_removes_invalid_emails(self) -> None:
        candidate = Candidate(
            candidate_id="C003",
            full_name="Jane Doe",
            emails=["invalid email", " [email@gmail.com](mailto:email@gmail.com) "],
            phones=["9876543210"],
            skills=["Python"],
            provenance={"source": "resume"},
        )

        profile = build_candidate_profile(candidate)

        self.assertEqual(profile["emails"], ["email@gmail.com"])
    self.assertEqual(profile["confidence_score"], {"resume": 0.8})

    def test_build_candidate_profile_includes_source_confidence_aliases(self) -> None:
        candidate = Candidate(
            candidate_id="C006",
            full_name="Jane Doe",
            emails=["jane@example.com"],
            phones=["9876543210"],
            skills=["Python"],
            provenance={"source": "recruiter_csv"},
        )

        profile = build_candidate_profile(candidate)

        self.assertEqual(profile["csvConfidence"], 0.9)
        self.assertEqual(profile["resumeConfidence"], 0.0)
        self.assertEqual(profile["githubConfidence"], 0.0)
        self.assertEqual(profile["overallConfidence"], 0.9)

    def test_build_candidate_profile_allows_missing_optional_values(self) -> None:
        candidate = Candidate(
            candidate_id="C004",
            full_name="",
            emails=[],
            phones=[],
            skills=[],
            provenance={},
        )

        profile = build_candidate_profile(candidate)

        self.assertEqual(profile["emails"], [])
        self.assertEqual(profile["phone"], "")
        self.assertEqual(profile["skills"], [])
        self.assertEqual(profile["confidence_score"], {})

    def test_build_candidate_profile_normalizes_missing_candidate_id_to_empty_string(self) -> None:
        profile = build_candidate_profile(Candidate(candidate_id=None))

        self.assertEqual(profile["candidate_id"], "")
        self.assertEqual(profile["emails"], [])
        self.assertEqual(profile["phone"], "")
        self.assertEqual(profile["skills"], [])

    def test_build_candidate_profile_includes_analysis_summary(self) -> None:
        profile = build_candidate_profile(
            Candidate(
                candidate_id="C005",
                full_name="Jane Doe",
                emails=["jane@example.com"],
                phones=[],
                skills=["Python"],
                provenance={"source": "csv"},
            )
        )

        self.assertIn("analysis", profile)
        self.assertEqual(profile["analysis"]["confidence_level"], "Medium")
        self.assertIn("mobile number", profile["analysis"]["issues"][0].lower())
        self.assertTrue(profile["analysis"]["missing_fields"]) 


if __name__ == "__main__":
    unittest.main()
