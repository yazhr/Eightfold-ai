from urllib.parse import urlparse

import requests

from src.models import Candidate


GITHUB_API_BASE_URL = "https://api.github.com"
GITHUB_PROFILE_BASE_URL = "https://github.com"
GITHUB_USERNAME_MAX_LENGTH = 39
REQUEST_TIMEOUT_SECONDS = 10


class GitHubParserError(ValueError):
    """Base error raised when GitHub candidate data cannot be parsed."""


class InvalidGitHubUsernameError(GitHubParserError):
    """Raised when the provided GitHub username is invalid."""


class InvalidGitHubUrlError(GitHubParserError):
    """Raised when the provided GitHub profile URL is invalid."""


class GitHubUserNotFoundError(GitHubParserError):
    """Raised when GitHub returns 404 for the requested user."""


class GitHubRateLimitExceededError(GitHubParserError):
    """Raised when the GitHub API rate limit has been exceeded."""


class GitHubNetworkError(GitHubParserError):
    """Raised when a network error occurs while calling GitHub."""


class GitHubParser:
    """Parser for public GitHub profile data."""

    def parse(self, username_or_url: str) -> Candidate:
        """Parse a GitHub username or profile URL into a Candidate object."""
        return parse_github_profile(username_or_url)


def parse_github_profile(username_or_url: str) -> Candidate:
    """Parse a GitHub username or profile URL into a canonical Candidate object."""
    username = _extract_username(username_or_url)
    profile = _get_json(f"{GITHUB_API_BASE_URL}/users/{username}")
    repositories = _get_json(f"{GITHUB_API_BASE_URL}/users/{username}/repos")

    return _candidate_from_github_data(username, profile, repositories)


def _extract_username(username_or_url: str) -> str:
    value = username_or_url.strip()
    if not value:
        raise InvalidGitHubUsernameError("GitHub username cannot be empty.")

    if value.startswith("github.com/"):
        value = f"https://{value}"
    elif value.startswith("www.github.com/"):
        value = f"https://{value}"

    if value.startswith(("http://", "https://")):
        return _extract_username_from_url(value)

    _validate_username(value)
    return value


def _extract_username_from_url(url: str) -> str:
    parsed_url = urlparse(url)

    if parsed_url.scheme not in {"http", "https"}:
        raise InvalidGitHubUrlError("GitHub profile URL must use HTTP or HTTPS.")

    if parsed_url.netloc.lower() not in {"github.com", "www.github.com"}:
        raise InvalidGitHubUrlError("GitHub profile URL must use github.com.")

    path_parts = [part for part in parsed_url.path.split("/") if part]
    if len(path_parts) != 1:
        raise InvalidGitHubUrlError("GitHub profile URL must point to a user profile.")

    username = path_parts[0]
    _validate_username(username)
    return username


def _validate_username(username: str) -> None:
    if len(username) > GITHUB_USERNAME_MAX_LENGTH:
        raise InvalidGitHubUsernameError("GitHub username is too long.")

    if username.startswith("-") or username.endswith("-"):
        raise InvalidGitHubUsernameError(
            "GitHub username cannot start or end with a hyphen."
        )

    if "--" in username:
        raise InvalidGitHubUsernameError(
            "GitHub username cannot contain consecutive hyphens."
        )

    if not all(character.isalnum() or character == "-" for character in username):
        raise InvalidGitHubUsernameError(
            "GitHub username can contain only letters, numbers, and hyphens."
        )


def _get_json(url: str) -> dict | list:
    try:
        response = requests.get(
            url,
            headers={"Accept": "application/vnd.github+json"},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise GitHubNetworkError("Network error while calling GitHub API.") from exc

    _raise_for_github_error(response)

    try:
        return response.json()
    except ValueError as exc:
        raise GitHubParserError("GitHub API returned invalid JSON.") from exc


def _raise_for_github_error(response: requests.Response) -> None:
    if response.status_code == 404:
        raise GitHubUserNotFoundError("GitHub user was not found.")

    if _is_rate_limited(response):
        raise GitHubRateLimitExceededError("GitHub API rate limit exceeded.")

    if response.status_code >= 400:
        raise GitHubParserError(
            f"GitHub API request failed with status code {response.status_code}."
        )


def _is_rate_limited(response: requests.Response) -> bool:
    remaining_requests = response.headers.get("X-RateLimit-Remaining")
    return response.status_code in {403, 429} and remaining_requests == "0"


def _candidate_from_github_data(
    username: str, profile: dict, repositories: list
) -> Candidate:
    full_name = _clean_string(profile.get("name")) or username
    headline = _clean_string(profile.get("bio"))
    location = _clean_string(profile.get("location"))
    profile_url = _clean_string(profile.get("html_url")) or (
        f"{GITHUB_PROFILE_BASE_URL}/{username}"
    )
    skills = _languages_from_repositories(repositories)
    public_repo_count = profile.get("public_repos")

    return Candidate(
        candidate_id=str(profile.get("id")) if profile.get("id") is not None else username,
        full_name=full_name,
        headline=headline or None,
        location=location or None,
        links={"github": profile_url},
        skills=skills,
        experience=[
            {
                "source": "github",
                "public_repository_count": public_repo_count,
            }
        ],
    )


def _languages_from_repositories(repositories: list) -> list[str]:
    languages = {
        _clean_string(repository.get("language"))
        for repository in repositories
        if isinstance(repository, dict)
    }

    return sorted(language for language in languages if language)


def _clean_string(value: object) -> str:
    if not isinstance(value, str):
        return ""

    return value.strip()
