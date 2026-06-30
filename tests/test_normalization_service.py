import unittest

from src.models import Candidate
from src.services import NormalizationService, normalize_candidate
from src.utils import Normalizer


class TestNormalizationService(unittest.TestCase):
    def test_normalizer_wrapper_delegates_to_service(self) -> None:
        candidate = Candidate(emails=[" JANE@Example.COM "])

        normalized_candidate = Normalizer().normalize(candidate)

        self.assertEqual(normalized_candidate.emails, ["jane@example.com"])

    def test_normalize_returns_new_candidate_without_mutating_original(self) -> None:
        candidate = Candidate(
            full_name="  Jane   Doe  ",
            emails=[" JANE@Example.COM "],
            phones=["202-555-0100"],
            skills=[" Python "],
        )

        normalized_candidate = NormalizationService().normalize(candidate)

        self.assertIsNot(normalized_candidate, candidate)
        self.assertEqual(candidate.full_name, "  Jane   Doe  ")
        self.assertEqual(candidate.emails, [" JANE@Example.COM "])
        self.assertEqual(candidate.phones, ["202-555-0100"])
        self.assertEqual(candidate.skills, [" Python "])

    def test_normalize_emails(self) -> None:
        candidate = Candidate(
            emails=[
                " JANE@Example.COM ",
                "jane@example.com",
                " OTHER@Example.COM ",
                "   ",
            ]
        )

        normalized_candidate = normalize_candidate(candidate)

        self.assertEqual(
            normalized_candidate.emails,
            ["jane@example.com", "other@example.com"],
        )

    def test_clean_email_should_strip_markdown_and_return_raw_email(self) -> None:
        candidate = Candidate(
            emails=["[rahul@gmail.com](mailto:rahul@gmail.com)"]
        )

        normalized_candidate = normalize_candidate(candidate)

        self.assertEqual(normalized_candidate.emails, ["rahul@gmail.com"])

    def test_clean_email_handles_whitespace_and_uppercase(self) -> None:
        candidate = Candidate(
            emails=[" EMAIL@GMAIL.COM "]
        )

        normalized_candidate = normalize_candidate(candidate)

        self.assertEqual(normalized_candidate.emails, ["email@gmail.com"])

    def test_clean_email_handles_plain_raw_string(self) -> None:
        candidate = Candidate(
            emails=[" email@gmail.com "]
        )

        normalized_candidate = normalize_candidate(candidate)

        self.assertEqual(normalized_candidate.emails, ["email@gmail.com"])

    def test_clean_email_rejects_invalid_value(self) -> None:
        candidate = Candidate(
            emails=["6@k.fs", "jane.doe@example.com"]
        )

        normalized_candidate = normalize_candidate(candidate)

        self.assertEqual(normalized_candidate.emails, ["jane.doe@example.com"])

    def test_normalize_phones(self) -> None:
        candidate = Candidate(
            phones=[
                "9876543210",
                " +91 98765 43210 ",
                "not-a-phone",
            ]
        )

        normalized_candidate = normalize_candidate(candidate)

        self.assertEqual(normalized_candidate.phones, ["+919876543210"])

    def test_normalize_skills(self) -> None:
        candidate = Candidate(
            skills=[" Python ", "Python", "python", " FastAPI  Developer ", ""]
        )

        normalized_candidate = normalize_candidate(candidate)

        self.assertEqual(
            normalized_candidate.skills,
            ["Python", "FastAPI Developer"],
        )

    def test_normalize_string_fields(self) -> None:
        candidate = Candidate(
            candidate_id=" candidate   123 ",
            full_name="  Jane   Marie   Doe ",
            location=" San   Francisco ",
            headline=" Backend    Engineer ",
            links={" github ": " https://github.com/jane   "},
        )

        normalized_candidate = normalize_candidate(candidate)

        self.assertEqual(normalized_candidate.candidate_id, "candidate 123")
        self.assertEqual(normalized_candidate.full_name, "Jane Marie Doe")
        self.assertEqual(normalized_candidate.location, "San Francisco")
        self.assertEqual(normalized_candidate.headline, "Backend Engineer")
        self.assertEqual(
            normalized_candidate.links,
            {"github": "https://github.com/jane"},
        )


if __name__ == "__main__":
    unittest.main()
