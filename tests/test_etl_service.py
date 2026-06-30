import unittest

from src.services import build_candidate_profile_from_sources


class TestEtlService(unittest.TestCase):
    def test_build_candidate_profile_from_sources_merges_csv_and_resume(self) -> None:
        recruiter_rows = [
            {
                "name": "Jane Doe",
                "email": "jane.doe@example.com",
                "phone": "9876543210",
                "company": "Acme Corp",
                "title": "Backend Engineer",
            }
        ]
        resume_text = (
            "Name: Jane Doe\n"
            "Email: jane.doe@example.com\n"
            "Phone: +1 415 555 0123\n"
            "Skills: Python, FastAPI\n"
        )

        profile = build_candidate_profile_from_sources(
            recruiter_csv_rows=recruiter_rows,
            resume_text=resume_text,
        )

        self.assertEqual(profile["candidate_id"], "UNKNOWN")
        self.assertEqual(profile["full_name"], "Jane Doe")
        self.assertIn("jane.doe@example.com", profile["emails"])
        self.assertEqual(profile["phone"], "+919876543210")
        self.assertIn("Python", profile["skills"])
        self.assertIn("FastAPI", profile["skills"])
        self.assertEqual(profile["confidence_score"]["skills"], 0.8)
        self.assertEqual(profile["provenance"]["skills"], ["resume"])


if __name__ == "__main__":
    unittest.main()
