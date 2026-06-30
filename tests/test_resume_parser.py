import unittest

from src.parsers import ResumeParserError, parse_resume_text


class TestResumeParser(unittest.TestCase):
    def test_parse_resume_text_extracts_candidate_fields(self) -> None:
        resume_text = (
            "Name: Jane Doe\n"
            "Email: jane.doe@example.com\n"
            "Phone: +1 415 555 0123\n"
            "Location: San Francisco\n"
            "Skills: Python, FastAPI, Docker\n"
        )

        candidate = parse_resume_text(resume_text)

        self.assertEqual(candidate.full_name, "Jane Doe")
        self.assertEqual(candidate.emails, ["jane.doe@example.com"])
        self.assertEqual(candidate.phones, ["+14155550123"])
        self.assertEqual(candidate.location, "San Francisco")
        self.assertEqual(candidate.skills, ["Python", "FastAPI", "Docker"])
        self.assertEqual(candidate.provenance, {"source": "resume"})

    def test_parse_resume_text_raises_for_empty_text(self) -> None:
        with self.assertRaises(ResumeParserError):
            parse_resume_text("")


if __name__ == "__main__":
    unittest.main()
