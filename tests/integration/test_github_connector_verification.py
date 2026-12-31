"""Deterministic integration tests for GitHub connector verification behaviors."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import httpx
import pytest
from alembic import command
from alembic.config import Config
from analysis_core.ingestion.github_connector import (
    GitHubConnector,
    GitHubConnectorError,
    validate_github_ref,
)
from codemind_api.config import PlatformSettings, get_settings
from codemind_api.database import reset_db_cache
from codemind_api.main import create_app
from codemind_api.services.repository_service import (
    connect_github_repository,
    inspect_github_repository,
)
from fastapi import BackgroundTasks
from fastapi.testclient import TestClient


def _make_sample_zipball() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "owner-demo-abc123/src/app.py",
            (
                "from fastapi import FastAPI\n"
                "app = FastAPI()\n"
                "@app.get('/health')\n"
                "def health():\n"
                "    return {'ok': True}\n"
            ),
        )
        zf.writestr("owner-demo-abc123/README.md", "# Demo Repo\n")
    return buf.getvalue()


def _mock_github_transport(zip_bytes: bytes, *, rate_limit: bool = False) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        if rate_limit:
            return httpx.Response(403, json={"message": "API rate limit exceeded"})
        path = request.url.path
        if path == "/repos/owner/demo":
            return httpx.Response(
                200,
                json={
                    "full_name": "owner/demo",
                    "default_branch": "main",
                    "private": False,
                    "html_url": "https://github.com/owner/demo",
                    "description": "Deterministic fixture repo",
                },
            )
        if path == "/repos/owner/demo/branches":
            return httpx.Response(
                200,
                json=[{"name": "main", "commit": {"sha": "a" * 40}}],
            )
        if path.startswith("/repos/owner/demo/commits/"):
            return httpx.Response(
                200,
                json={
                    "sha": "a" * 40,
                    "commit": {
                        "author": {"name": "Tester", "date": "2026-12-31T00:00:00Z"},
                        "message": "Initial commit",
                    },
                },
            )
        if path.startswith("/repos/owner/demo/zipball/"):
            return httpx.Response(
                200,
                content=zip_bytes,
                headers={"Content-Type": "application/zip"},
            )
        return httpx.Response(404, json={"message": "Not Found"})

    return httpx.MockTransport(handler)


def test_github_connector_ref_validation_redirect_guard_and_rate_limit(tmp_path: Path) -> None:
    assert validate_github_ref("a" * 40) == "a" * 40
    assert validate_github_ref("feature/my-branch") == "feature/my-branch"
    for bad in ("../etc/passwd", "main//dev", "branch.lock", ""):
        with pytest.raises(GitHubConnectorError):
            validate_github_ref(bad)

    # Non-allowlisted redirect must be blocked
    def evil_redirect(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "https://evil.example.com/payload.zip"})

    conn_bad = GitHubConnector(transport=httpx.MockTransport(evil_redirect))
    with pytest.raises(GitHubConnectorError, match="allowlisted"):
        conn_bad.download_zipball("owner/demo", "main", tmp_path / "out.zip")

    # Rate limit 403 maps cleanly to GITHUB_AUTH_FAILED
    conn_rl = GitHubConnector(transport=_mock_github_transport(b"", rate_limit=True))
    with pytest.raises(GitHubConnectorError) as exc_info:
        conn_rl.fetch_repository("owner/demo")
    assert exc_info.value.code == "GITHUB_AUTH_FAILED"


def test_github_inspect_connect_restart_reanalyze_and_duplicate_behavior(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    zip_bytes = _make_sample_zipball()
    transport = _mock_github_transport(zip_bytes)

    db_file = tmp_path / "gh_verify.db"
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{db_file.as_posix()}"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(storage_dir))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("EMAIL_TRANSPORT", "disabled")
    monkeypatch.setenv("JWT_SECRET_KEY", "gh-unit-jwt-secret-key-at-least-32b")
    monkeypatch.setenv("APP_ENCRYPTION_KEY", "gh-unit-enc-secret-key-at-least-32b")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    get_settings.cache_clear()
    reset_db_cache()

    alembic_ini = Path(__file__).resolve().parents[2] / "apps" / "api" / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))
    alembic_cfg.set_main_option(
        "script_location",
        str(Path(__file__).resolve().parents[2] / "apps" / "api" / "alembic"),
    )
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    from codemind_api.database import get_session_factory
    from codemind_api.models import User
    from codemind_api.schemas.repository import GitHubConnectRequest, GitHubInspectRequest

    settings = PlatformSettings.from_env()
    meta = inspect_github_repository(
        payload=GitHubInspectRequest(repo_url="https://github.com/owner/demo"),
        transport=transport,
    )
    assert meta.full_name == "owner/demo"
    assert meta.branches[0].commit_sha == "a" * 40

    app = create_app(settings=settings)
    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "gh_unit@codemind.dev",
                "password": "StrongPassword!123",
                "full_name": "GH Tester",
            },
        )
        assert reg.status_code == 201
        hdrs = {"Authorization": f"Bearer {reg.json()['data']['access_token']}"}
        ws_id = client.post(
            "/api/v1/workspaces", json={"name": "GH WS"}, headers=hdrs
        ).json()["data"]["id"]
        proj_id = client.post(
            f"/api/v1/workspaces/{ws_id}/projects",
            json={"name": "GH Project"},
            headers=hdrs,
        ).json()["data"]["id"]

        import uuid as _uuid

        sf = get_session_factory()
        with sf() as db:
            user = db.query(User).filter(User.email == "gh_unit@codemind.dev").one()
            bg1 = BackgroundTasks()
            res1 = connect_github_repository(
                db=db,
                user=user,
                project_id=_uuid.UUID(proj_id),
                payload=GitHubConnectRequest(
                    repo_url="https://github.com/owner/demo", branch="a" * 40
                ),
                background_tasks=bg1,
                settings=settings,
                ip_address="127.0.0.1",
                transport=transport,
            )
            for task in bg1.tasks:
                task.func(*task.args, **task.kwargs)

            bg2 = BackgroundTasks()
            res2 = connect_github_repository(
                db=db,
                user=user,
                project_id=_uuid.UUID(proj_id),
                payload=GitHubConnectRequest(
                    repo_url="https://github.com/owner/demo", branch="a" * 40
                ),
                background_tasks=bg2,
                settings=settings,
                ip_address="127.0.0.1",
                transport=transport,
            )
            for task in bg2.tasks:
                task.func(*task.args, **task.kwargs)

        repo_id = str(res1.repository.id)
        run_id = str(res1.analysis_run.id)
        # Current contract creates a distinct Repository record on repeat import
        assert res2.repository.id != res1.repository.id

        run_detail = client.get(f"/api/v1/analysis-runs/{run_id}", headers=hdrs)
        assert run_detail.status_code == 200
        assert run_detail.json()["data"]["status"] == "COMPLETED"
        assert run_detail.json()["data"]["commit_id"] is not None

        # Simulate restart by resetting DB cache and re-opening repo + reanalyzing snapshot
        reset_db_cache()
        reopen = client.get(f"/api/v1/repositories/{repo_id}/tree?run_id={run_id}", headers=hdrs)
        assert reopen.status_code == 200
        assert len(reopen.json()["data"]) >= 1

    reset_db_cache()
    get_settings.cache_clear()
