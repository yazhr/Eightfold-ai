import unittest
from unittest.mock import Mock, patch

import requests

from src.parsers import (
    GitHubNetworkError,
    GitHubParser,
    GitHubRateLimitExceededError,
    GitHubUserNotFoundError,
    InvalidGitHubUrlError,
    InvalidGitHubUsernameError,
    parse_github_profile,
)


class TestGitHubParser(unittest.TestCase):
    @patch("src.parsers.github_parser.requests.get")
    def test_github_parser_class_delegates_to_parser_function(
        self, mock_get: Mock
    ) -> None:
        mock_get.side_effect = [
            self._response(
                200,
                {
                    "id": 583231,
                    "name": "Octocat",
                    "bio": "GitHub mascot",
                    "html_url": "https://github.com/octocat",
                    "location": "San Francisco",
                    "public_repos": 8,
                },
            ),
            self._response(200, [{"language": "Ruby"}]),
        ]

        candidate = GitHubParser().parse("octocat")

        self.assertEqual(candidate.full_name, "Octocat")
        self.assertEqual(candidate.candidate_id, "583231")
        self.assertEqual(candidate.skills, ["Ruby"])

    @patch("src.parsers.github_parser.requests.get")
    def test_parse_github_profile_from_username(self, mock_get: Mock) -> None:
        mock_get.side_effect = [
            self._response(
                200,
                {
                    "name": "Yaz HR",
                    "bio": "Python backend engineer",
                    "html_url": "https://github.com/yazhr",
                    "location": "Chennai",
                    "public_repos": 12,
                },
            ),
            self._response(
                200,
                [
                    {"language": "Python"},
                    {"language": "JavaScript"},
                    {"language": "Python"},
                    {"language": None},
                ],
            ),
        ]

        candidate = parse_github_profile("yazhr")

        self.assertEqual(candidate.full_name, "Yaz HR")
        self.assertEqual(candidate.headline, "Python backend engineer")
        self.assertEqual(candidate.links, {"github": "https://github.com/yazhr"})
        self.assertEqual(candidate.location, "Chennai")
        self.assertEqual(candidate.skills, ["JavaScript", "Python"])
        self.assertEqual(
            candidate.experience,
            [{"source": "github", "public_repository_count": 12}],
        )

    @patch("src.parsers.github_parser.requests.get")
    def test_parse_github_profile_from_url(self, mock_get: Mock) -> None:
        mock_get.side_effect = [
            self._response(
                200,
                {
                    "name": None,
                    "bio": "",
                    "html_url": "https://github.com/yazhr",
                    "location": None,
                    "public_repos": 3,
                },
            ),
            self._response(200, []),
        ]

        candidate = parse_github_profile("https://github.com/yazhr")

        self.assertEqual(candidate.full_name, "yazhr")
        self.assertEqual(candidate.links, {"github": "https://github.com/yazhr"})
        self.assertEqual(candidate.skills, [])

    def test_parse_github_profile_rejects_invalid_username(self) -> None:
        with self.assertRaises(InvalidGitHubUsernameError):
            parse_github_profile("bad_user")

    def test_parse_github_profile_rejects_invalid_url(self) -> None:
        with self.assertRaises(InvalidGitHubUrlError):
            parse_github_profile("https://example.com/yazhr")

    @patch("src.parsers.github_parser.requests.get")
    def test_parse_github_profile_handles_user_not_found(self, mock_get: Mock) -> None:
        mock_get.return_value = self._response(404, {"message": "Not Found"})

        with self.assertRaises(GitHubUserNotFoundError):
            parse_github_profile("missing-user")

    @patch("src.parsers.github_parser.requests.get")
    def test_parse_github_profile_handles_rate_limit(self, mock_get: Mock) -> None:
        mock_get.return_value = self._response(
            403,
            {"message": "API rate limit exceeded"},
            headers={"X-RateLimit-Remaining": "0"},
        )

        with self.assertRaises(GitHubRateLimitExceededError):
            parse_github_profile("yazhr")

    @patch("src.parsers.github_parser.requests.get")
    def test_parse_github_profile_handles_network_errors(self, mock_get: Mock) -> None:
        mock_get.side_effect = requests.ConnectionError("connection failed")

        with self.assertRaises(GitHubNetworkError):
            parse_github_profile("yazhr")

    def _response(
        self, status_code: int, payload: object, headers: dict[str, str] | None = None
    ) -> Mock:
        response = Mock()
        response.status_code = status_code
        response.headers = headers or {}
        response.json.return_value = payload
        return response


if __name__ == "__main__":
    unittest.main()
