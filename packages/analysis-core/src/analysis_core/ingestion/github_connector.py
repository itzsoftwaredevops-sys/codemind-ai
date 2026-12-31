"""Secure GitHub repository metadata, branch, commit, and zipball connector."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin, urlparse

import httpx


class GitHubConnectorError(ValueError):
    """Raised when a GitHub repository cannot be validated or retrieved."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


_SLUG_RE = re.compile(r"^([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)$")
_REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-/]{0,254}$")
_ALLOWED_REDIRECT_HOSTS = frozenset(
    {
        "api.github.com",
        "codeload.github.com",
        "github.com",
        "www.github.com",
    }
)


def validate_github_ref(ref: str) -> str:
    """Strictly validate a Git branch, tag, or commit SHA ref before URL path interpolation."""
    cleaned = ref.strip()
    if (
        not cleaned
        or not _REF_RE.match(cleaned)
        or ".." in cleaned
        or "//" in cleaned
        or cleaned.endswith("/")
        or cleaned.endswith(".lock")
    ):
        raise GitHubConnectorError(
            "INVALID_GITHUB_REF",
            "Invalid Git branch, tag, or commit reference.",
        )
    return cleaned


@dataclass(frozen=True)
class GitHubRepoMetadata:
    """Normalized GitHub repository metadata."""

    owner: str
    repo: str
    full_name: str
    default_branch: str
    is_private: bool
    html_url: str
    description: str | None


@dataclass(frozen=True)
class GitHubBranchInfo:
    """GitHub branch head information."""

    name: str
    commit_sha: str


@dataclass(frozen=True)
class GitHubCommitInfo:
    """GitHub commit metadata."""

    sha: str
    author_name: str
    message: str
    committed_at: str | None


def parse_github_target(repo_url_or_slug: str) -> tuple[str, str]:
    """Validate and extract (owner, repo) strictly from a GitHub URL or owner/repo slug."""
    raw = repo_url_or_slug.strip()
    if not raw:
        raise GitHubConnectorError("INVALID_GITHUB_REPO", "GitHub repository URL is required.")

    if "://" in raw:
        parsed = urlparse(raw)
        if parsed.scheme != "https" or (parsed.hostname or "").lower() not in {
            "github.com",
            "www.github.com",
        }:
            raise GitHubConnectorError(
                "INVALID_GITHUB_HOST",
                "Only https://github.com/<owner>/<repo> URLs are permitted.",
            )
        path_clean = parsed.path.strip("/").removesuffix(".git")
    else:
        path_clean = raw.strip("/").removesuffix(".git")

    match = _SLUG_RE.match(path_clean)
    if not match:
        raise GitHubConnectorError(
            "INVALID_GITHUB_REPO",
            "Repository must be in the form https://github.com/<owner>/<repo> or <owner>/<repo>.",
        )
    owner, repo = match.group(1), match.group(2)
    if owner in {".", ".."} or repo in {".", ".."}:
        raise GitHubConnectorError("INVALID_GITHUB_REPO", "Invalid repository owner or name.")
    return owner, repo


class GitHubConnector:
    """Read-only GitHub REST API v3 connector with strict host and token hygiene."""

    BASE_URL = "https://api.github.com"

    def __init__(
        self,
        *,
        token: str | None = None,
        transport: httpx.BaseTransport | None = None,
        timeout_seconds: float = 45.0,
        download_timeout_seconds: float = 90.0,
        max_retries: int = 2,
    ) -> None:
        self._token = token.strip() if token and token.strip() else None
        self._transport = transport
        self._timeout = timeout_seconds
        self._download_timeout = download_timeout_seconds
        self._max_retries = max(0, max_retries)

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "CODEMIND-AI-Ingestion/0.2",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def _validate_redirect_response(self, response: httpx.Response) -> None:
        if not response.is_redirect:
            return
        location = response.headers.get("location")
        if not location:
            raise GitHubConnectorError(
                "INVALID_GITHUB_REDIRECT",
                "GitHub redirect response missing Location header.",
            )
        target = urljoin(str(response.url), location)
        parsed = urlparse(target)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or host not in _ALLOWED_REDIRECT_HOSTS:
            raise GitHubConnectorError(
                "INVALID_GITHUB_REDIRECT",
                f"Blocked redirect outside allowlisted GitHub domains: {host or 'unknown'}.",
            )

    def _client(self, *, timeout_override: float | None = None) -> httpx.Client:
        return httpx.Client(
            base_url=self.BASE_URL,
            headers=self._headers(),
            timeout=timeout_override if timeout_override is not None else self._timeout,
            follow_redirects=True,
            event_hooks={"response": [self._validate_redirect_response]},
            transport=self._transport,
        )

    def _handle_error_response(self, resp: httpx.Response, owner: str, repo: str) -> None:
        if resp.status_code == 404:
            raise GitHubConnectorError(
                "GITHUB_REPO_NOT_FOUND",
                f"Repository '{owner}/{repo}' was not found or requires authorization.",
            )
        if resp.status_code in {401, 403}:
            raise GitHubConnectorError(
                "GITHUB_AUTH_FAILED",
                "GitHub rejected the request (missing/invalid token or rate limit reached).",
            )
        if resp.status_code >= 400:
            raise GitHubConnectorError(
                "GITHUB_API_ERROR",
                f"GitHub API returned status {resp.status_code}.",
            )

    def _get_json(
        self,
        path: str,
        *,
        owner: str,
        repo: str,
        error_message: str,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """Execute a GET JSON request with bounded retry on transient transport failures."""
        total_attempts = self._max_retries + 1
        last_exc: httpx.HTTPError | None = None
        for attempt in range(total_attempts):
            try:
                with self._client() as client:
                    resp = client.get(path, params=params)
                    self._handle_error_response(resp, owner, repo)
                    return resp.json()
            except httpx.TransportError as exc:
                last_exc = exc
                if attempt + 1 < total_attempts:
                    continue
            except httpx.HTTPError as exc:
                raise GitHubConnectorError("GITHUB_NETWORK_ERROR", error_message) from exc
        raise GitHubConnectorError("GITHUB_NETWORK_ERROR", error_message) from last_exc

    def fetch_repository(self, repo_url_or_slug: str) -> GitHubRepoMetadata:
        """Fetch repository metadata and default branch."""
        owner, repo = parse_github_target(repo_url_or_slug)
        data = self._get_json(
            f"/repos/{owner}/{repo}",
            owner=owner,
            repo=repo,
            error_message="Unable to connect to GitHub API.",
        )

        return GitHubRepoMetadata(
            owner=owner,
            repo=repo,
            full_name=str(data.get("full_name", f"{owner}/{repo}")),
            default_branch=str(data.get("default_branch", "main")),
            is_private=bool(data.get("private", False)),
            html_url=str(data.get("html_url", f"https://github.com/{owner}/{repo}")),
            description=(
                data.get("description") if isinstance(data.get("description"), str) else None
            ),
        )

    def list_branches(self, repo_url_or_slug: str) -> list[GitHubBranchInfo]:
        """List branches for a GitHub repository."""
        owner, repo = parse_github_target(repo_url_or_slug)
        items = self._get_json(
            f"/repos/{owner}/{repo}/branches",
            owner=owner,
            repo=repo,
            params={"per_page": 50},
            error_message="Unable to fetch branches from GitHub API.",
        )

        branches: list[GitHubBranchInfo] = []
        if isinstance(items, list):
            for entry in items:
                if isinstance(entry, dict) and "name" in entry:
                    commit_obj = entry.get("commit", {})
                    sha = commit_obj.get("sha", "") if isinstance(commit_obj, dict) else ""
                    branches.append(GitHubBranchInfo(name=str(entry["name"]), commit_sha=str(sha)))
        return branches

    def fetch_commit(self, repo_url_or_slug: str, ref: str) -> GitHubCommitInfo:
        """Fetch commit metadata for a branch or SHA ref."""
        owner, repo = parse_github_target(repo_url_or_slug)
        clean_ref = validate_github_ref(ref)
        quoted_ref = quote(clean_ref, safe="/")
        data = self._get_json(
            f"/repos/{owner}/{repo}/commits/{quoted_ref}",
            owner=owner,
            repo=repo,
            error_message="Unable to fetch commit metadata from GitHub API.",
        )

        commit_block = data.get("commit", {}) if isinstance(data, dict) else {}
        author_block = commit_block.get("author", {}) if isinstance(commit_block, dict) else {}
        return GitHubCommitInfo(
            sha=str(data.get("sha", clean_ref)),
            author_name=str(author_block.get("name", "Unknown")),
            message=str(commit_block.get("message", ""))[:500],
            committed_at=(
                str(author_block["date"]) if isinstance(author_block.get("date"), str) else None
            ),
        )

    def download_zipball(
        self,
        repo_url_or_slug: str,
        ref: str,
        dest_zip: Path,
        *,
        max_bytes: int = 100 * 1024 * 1024,
        cancel_check: Callable[[], bool] | None = None,
    ) -> Path:
        """Stream repository zipball safely via .part staging with bounded retries and cleanup."""
        owner, repo = parse_github_target(repo_url_or_slug)
        clean_ref = validate_github_ref(ref)
        quoted_ref = quote(clean_ref, safe="/")
        dest_zip.parent.mkdir(parents=True, exist_ok=True)
        part_path = dest_zip.with_name(f"{dest_zip.name}.part")
        total_attempts = self._max_retries + 1
        last_exc: httpx.HTTPError | None = None

        for attempt in range(total_attempts):
            written = 0
            part_path.unlink(missing_ok=True)
            try:
                if cancel_check is not None and cancel_check():
                    raise GitHubConnectorError(
                        "GITHUB_DOWNLOAD_CANCELLED",
                        "GitHub archive download was cancelled.",
                    )
                with self._client(timeout_override=self._download_timeout) as client:
                    zip_url = f"/repos/{owner}/{repo}/zipball/{quoted_ref}"
                    with client.stream("GET", zip_url) as resp:
                        self._handle_error_response(resp, owner, repo)
                        with part_path.open("wb") as fh:
                            for chunk in resp.iter_bytes(chunk_size=65_536):
                                if cancel_check is not None and cancel_check():
                                    raise GitHubConnectorError(
                                        "GITHUB_DOWNLOAD_CANCELLED",
                                        "GitHub archive download was cancelled.",
                                    )
                                written += len(chunk)
                                if written > max_bytes:
                                    raise GitHubConnectorError(
                                        "ARCHIVE_TOO_LARGE",
                                        "GitHub archive exceeds maximum allowed upload size.",
                                    )
                                fh.write(chunk)
                part_path.replace(dest_zip)
                return dest_zip
            except GitHubConnectorError:
                part_path.unlink(missing_ok=True)
                raise
            except httpx.TransportError as exc:
                part_path.unlink(missing_ok=True)
                last_exc = exc
                if attempt + 1 < total_attempts:
                    continue
            except httpx.HTTPError as exc:
                part_path.unlink(missing_ok=True)
                raise GitHubConnectorError(
                    "GITHUB_NETWORK_ERROR",
                    "Unable to download repository archive from GitHub.",
                ) from exc

        part_path.unlink(missing_ok=True)
        raise GitHubConnectorError(
            "GITHUB_NETWORK_ERROR",
            "Unable to download repository archive from GitHub.",
        ) from last_exc
