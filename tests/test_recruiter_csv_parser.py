import tempfile
import unittest
from pathlib import Path


from src.parsers import RecruiterCsvParserError, parse_recruiter_csv


class TestRecruiterCsvParser(unittest.TestCase):
    def test_parse_recruiter_csv_returns_candidate(self) -> None:
        csv_file = self._write_csv(
            "name,email,phone,company,title\n"
            "Jane Doe,jane@example.com,555-0100,Acme,Backend Engineer\n"
        )

        candidate = parse_recruiter_csv(csv_file)

        self.assertEqual(candidate.full_name, "Jane Doe")
        self.assertEqual(candidate.emails, ["jane@example.com"])
        self.assertEqual(candidate.phones, ["555-0100"])
        self.assertEqual(candidate.headline, "Backend Engineer")
        self.assertEqual(
            candidate.experience,
            [{"company": "Acme", "title": "Backend Engineer"}],
        )
        self.assertEqual(candidate.provenance["source"], "recruiter_csv")
        self.assertEqual(candidate.provenance["row_number"], 2)

    def test_parse_recruiter_csv_handles_missing_values(self) -> None:
        csv_file = self._write_csv(
            "name,email,phone,company,title\n"
            "Jane Doe,,555-0100,,\n"
        )

        candidate = parse_recruiter_csv(csv_file)

        self.assertEqual(candidate.full_name, "Jane Doe")
        self.assertEqual(candidate.emails, [])
        self.assertEqual(candidate.phones, ["555-0100"])
        self.assertIsNone(candidate.headline)
        self.assertEqual(candidate.experience, [])

    def test_parse_recruiter_csv_supports_alias_columns(self) -> None:
        csv_file = self._write_csv(
            "Full Name,Email,Phone,Role,Skills\n"
            "Yazhini R,yazhini@example.com,9876543210,AI Student,Python; Java\n"
        )

        candidate = parse_recruiter_csv(csv_file)

        self.assertEqual(candidate.full_name, "Yazhini R")
        self.assertEqual(candidate.emails, ["yazhini@example.com"])
        self.assertEqual(candidate.phones, ["9876543210"])
        self.assertEqual(candidate.headline, "AI Student")
        self.assertEqual(candidate.skills, ["Python", "Java"])

    def test_parse_recruiter_csv_rejects_empty_csv(self) -> None:
        csv_file = self._write_csv("")

        with self.assertRaisesRegex(RecruiterCsvParserError, "empty"):
            parse_recruiter_csv(csv_file)

    def test_parse_recruiter_csv_parses_minimum_required_columns(self) -> None:
        csv_file = self._write_csv(
            "name,email,phone\n"
            "Jane Doe,jane@example.com,555-0100\n"
        )

        candidate = parse_recruiter_csv(csv_file)

        self.assertEqual(candidate.full_name, "Jane Doe")
        self.assertEqual(candidate.emails, ["jane@example.com"])
        self.assertEqual(candidate.phones, ["555-0100"])
        self.assertEqual(candidate.experience, [])

    def test_parse_recruiter_csv_rejects_invalid_csv(self) -> None:
        csv_file = self._write_csv(
            "name,email,phone,company,title\n"
            '"Jane Doe,jane@example.com,555-0100,Acme,Backend Engineer\n'
        )

        with self.assertRaisesRegex(
            RecruiterCsvParserError, "Invalid recruiter CSV format"
        ):
            parse_recruiter_csv(csv_file)

    def _write_csv(self, content: str) -> Path:
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)

        csv_file = Path(temp_dir.name) / "candidate.csv"
        csv_file.write_text(content, encoding="utf-8")

        return csv_file


if __name__ == "__main__":
    unittest.main()
