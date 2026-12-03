"""Unit and security tests for Phase 2 ingestion: archive safety, indexing, and GitHub."""

from __future__ import annotations

import io
import json
import stat
import zipfile
from pathlib import Path

import httpx
import pytest
from analysis_core.ingestion.archive import (
    ArchiveLimits,
    ArchiveSecurityError,
    safe_extract_zip,
)
from analysis_core.ingestion.framework_detector import detect_frameworks
from analysis_core.ingestion.github_connector import (
    GitHubConnector,
    GitHubConnectorError,
    parse_github_target,
)
from analysis_core.ingestion.indexer import index_repository
from analysis_core.ingestion.language_detector import SupportTier


def _write_zip(path: Path, entries: list[tuple[str, bytes]]) -> Path:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries:
            zf.writestr(name, data)
    return path


def test_safe_extract_zip_unwraps_root_and_extracts_cleanly(tmp_path: Path) -> None:
    zip_path = _write_zip(
        tmp_path / "repo.zip",
        [
            ("my-repo-main/README.md", b"# Sample\n"),
            ("my-repo-main/src/app.py", b"from fastapi import FastAPI\napp = FastAPI()\n"),
        ],
    )
    out_dir = tmp_path / "extracted"
    summary = safe_extract_zip(zip_path, out_dir)
    assert summary.extracted_files == 2
    assert summary.unwrapped_root_folder == "my-repo-main"
    assert (out_dir / "README.md").is_file()
    assert (out_dir / "src" / "app.py").is_file()


@pytest.mark.parametrize(
    "bad_entry",
    [
        "../../escape.txt",
        "subdir/../../escape.txt",
        "/etc/passwd",
        "C:\\Windows\\system32\\evil.txt",
    ],
)
def test_safe_extract_zip_rejects_path_traversal(tmp_path: Path, bad_entry: str) -> None:
    zip_path = _write_zip(tmp_path / "slip.zip", [(bad_entry, b"malicious")])
    with pytest.raises(ArchiveSecurityError) as exc_info:
        safe_extract_zip(zip_path, tmp_path / "out")
    assert exc_info.value.code == "PATH_TRAVERSAL_DETECTED"


def test_safe_extract_zip_rejects_symlinks(tmp_path: Path) -> None:
    zip_path = tmp_path / "symlink.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        info = zipfile.ZipInfo("link.txt")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        zf.writestr(info, b"/etc/passwd")

    with pytest.raises(ArchiveSecurityError) as exc_info:
        safe_extract_zip(zip_path, tmp_path / "out")
    assert exc_info.value.code == "SYMLINK_NOT_ALLOWED"


def test_safe_extract_zip_rejects_archive_bomb_limit(tmp_path: Path) -> None:
    payload = b"A" * 10_000
    zip_path = _write_zip(tmp_path / "bomb.zip", [("big.txt", payload)])
    limits = ArchiveLimits(max_upload_bytes=100_000, max_extracted_bytes=2_048, max_files=100)
    with pytest.raises(ArchiveSecurityError) as exc_info:
        safe_extract_zip(zip_path, tmp_path / "out", limits=limits)
    assert exc_info.value.code == "ARCHIVE_BOMB_DETECTED"


def test_indexer_language_and_framework_detection(tmp_path: Path) -> None:
    repo_dir = tmp_path / "sample_repo"
    (repo_dir / "backend").mkdir(parents=True)
    (repo_dir / "frontend" / "src").mkdir(parents=True)
    (repo_dir / "node_modules" / "pkg").mkdir(parents=True)
    (repo_dir / "cmd").mkdir(parents=True)

    (repo_dir / "pyproject.toml").write_text(
        '[project]\nname = "demo"\ndependencies = ["fastapi>=0.115"]\n',
        encoding="utf-8",
    )
    (repo_dir / "backend" / "main.py").write_text(
        "from fastapi import FastAPI\napp = FastAPI()\n",
        encoding="utf-8",
    )
    (repo_dir / "frontend" / "package.json").write_text(
        json.dumps({"dependencies": {"next": "15.0.0", "react": "19.0.0"}}),
        encoding="utf-8",
    )
    (repo_dir / "frontend" / "src" / "page.tsx").write_text(
        'import React from "react";\nexport default function Home() { return null; }\n',
        encoding="utf-8",
    )
    (repo_dir / "cmd" / "main.go").write_text("package main\nfunc main() {}\n", encoding="utf-8")
    (repo_dir / "node_modules" / "pkg" / "index.js").write_text("module.exports = {};\n")

    index = index_repository(repo_dir)
    paths = {f.path for f in index.files}
    assert "backend/main.py" in paths
    assert "frontend/src/page.tsx" in paths
    assert "node_modules/pkg/index.js" not in paths
    assert "pyproject.toml" in index.manifests
    assert "frontend/package.json" in index.manifests

    lang_tiers = {agg.language: agg.support_tier for agg in index.languages}
    assert lang_tiers["Python"] == SupportTier.FULL
    assert lang_tiers["TypeScript"] == SupportTier.FULL
    assert lang_tiers["Go"] == SupportTier.DETECTED_ONLY

    frameworks = {fw.name: fw for fw in detect_frameworks(repo_dir, index.files)}
    assert "FastAPI" in frameworks
    assert "Next.js" in frameworks
    assert "React" in frameworks
    assert any("pyproject.toml" in ev for ev in frameworks["FastAPI"].evidence)


@pytest.mark.parametrize(
    "bad_target",
    [
        "http://github.com/org/repo",
        "https://evil.example.com/org/repo",
        "https://github.com/only-owner",
        "",
    ],
)
def test_github_target_rejects_ssrf_and_invalid_urls(bad_target: str) -> None:
    with pytest.raises(GitHubConnectorError):
        parse_github_target(bad_target)


def test_github_connector_fetches_metadata_branches_and_zipball(tmp_path: Path) -> None:
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as zf:
        zf.writestr("acme-demo-abc123/app.py", b"print('ok')\n")
    zip_bytes = zip_buf.getvalue()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/repos/acme/demo":
            return httpx.Response(
                200,
                json={
                    "full_name": "acme/demo",
                    "default_branch": "main",
                    "private": False,
                    "html_url": "https://github.com/acme/demo",
                    "description": "Demo repo",
                },
            )
        if request.url.path == "/repos/acme/demo/branches":
            return httpx.Response(
                200,
                json=[{"name": "main", "commit": {"sha": "abc123def"}}],
            )
        if request.url.path == "/repos/acme/demo/commits/main":
            return httpx.Response(
                200,
                json={
                    "sha": "abc123def",
                    "commit": {
                        "message": "Initial commit",
                        "author": {"name": "Alice", "date": "2026-12-01T10:00:00Z"},
                    },
                },
            )
        if request.url.path == "/repos/acme/demo/zipball/main":
            return httpx.Response(200, content=zip_bytes)
        return httpx.Response(404)

    connector = GitHubConnector(transport=httpx.MockTransport(handler))
    meta = connector.fetch_repository("https://github.com/acme/demo.git")
    assert meta.full_name == "acme/demo"
    assert meta.default_branch == "main"

    branches = connector.list_branches("acme/demo")
    assert len(branches) == 1
    assert branches[0].commit_sha == "abc123def"

    dest_zip = connector.download_zipball("acme/demo", "main", tmp_path / "dl.zip")
    assert dest_zip.is_file()
    assert zipfile.is_zipfile(dest_zip)


@pytest.mark.parametrize(
    "bad_ref",
    [
        "../../etc/passwd",
        "main?per_page=100",
        "main#fragment",
        "main%2f../secrets",
        "/leading-slash",
        "bad ref",
        "",
    ],
)
def test_github_connector_rejects_malicious_refs(tmp_path: Path, bad_ref: str) -> None:
    connector = GitHubConnector(transport=httpx.MockTransport(lambda req: httpx.Response(200)))
    with pytest.raises(GitHubConnectorError) as commit_exc:
        connector.fetch_commit("acme/demo", bad_ref)
    assert commit_exc.value.code == "INVALID_GITHUB_REF"

    with pytest.raises(GitHubConnectorError) as zip_exc:
        connector.download_zipball("acme/demo", bad_ref, tmp_path / "dl.zip")
    assert zip_exc.value.code == "INVALID_GITHUB_REF"


def test_github_connector_blocks_disallowed_redirect_hosts(tmp_path: Path) -> None:
    def redirect_handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.github.com":
            return httpx.Response(
                302,
                headers={"location": "https://evil.internal.example/payload.zip"},
            )
        return httpx.Response(200, content=b"should-never-fetch")

    connector = GitHubConnector(transport=httpx.MockTransport(redirect_handler))
    with pytest.raises(GitHubConnectorError) as exc_info:
        connector.download_zipball("acme/demo", "main", tmp_path / "dl.zip")
    assert exc_info.value.code == "INVALID_GITHUB_REDIRECT"
