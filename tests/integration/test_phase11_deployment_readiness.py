"""Integration tests for Phase 11 deployment readiness, JSON logging, cookies, and beta gate."""

from __future__ import annotations

import json
import logging
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from codemind_api.config import PlatformSettings, get_settings
from codemind_api.core.logging import configure_logging
from codemind_api.database import reset_db_cache
from codemind_api.main import create_app
from fastapi.testclient import TestClient


def _migrate_sqlite(db_file: Path) -> str:
    db_url = f"sqlite:///{db_file.as_posix()}"
    alembic_ini = Path(__file__).resolve().parents[2] / "apps" / "api" / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))
    alembic_cfg.set_main_option(
        "script_location",
        str(Path(__file__).resolve().parents[2] / "apps" / "api" / "alembic"),
    )
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")
    return db_url


@pytest.fixture()
def beta_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    db_url = _migrate_sqlite(tmp_path / "phase11_beta.db")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(tmp_path / "storage"))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase11-beta-jwt-secret-key-32bytes!")
    monkeypatch.setenv("APP_ENCRYPTION_KEY", "phase11-beta-encryption-key-32bytes!")
    monkeypatch.setenv("COOKIE_SECURE", "true")
    monkeypatch.setenv("COOKIE_DOMAIN", ".codemind.test")
    monkeypatch.setenv("COOKIE_SAMESITE", "strict")
    monkeypatch.setenv("INVITE_ONLY_REGISTRATION", "true")
    monkeypatch.setenv("BETA_INVITE_CODES", "BETA-ALPHA-2026, BETA-RESEARCH-02")
    monkeypatch.setenv("BETA_ALLOWED_EMAILS", "advisor@university.edu")

    get_settings.cache_clear()
    reset_db_cache()
    settings = PlatformSettings.from_env()
    app = create_app(settings=settings)
    with TestClient(app) as client:
        yield client
    reset_db_cache()
    get_settings.cache_clear()


def test_readiness_endpoint_reports_ready_and_unhealthy_states(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_url = _migrate_sqlite(tmp_path / "phase11_ready.db")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(tmp_path / "storage"))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:1/0")

    get_settings.cache_clear()
    reset_db_cache()
    ready_app = create_app(settings=PlatformSettings.from_env())
    with TestClient(ready_app) as client:
        res = client.get("/api/v1/ready")
        assert res.status_code == 200
        data = res.json()["data"]
        assert data["status"] == "ready"
        assert data["checks"]["database"] == "ok"
        assert data["checks"]["storage"] == "ok"
        assert data["checks"]["redis"] == "optional_unavailable"

    # GCS without bucket or Celery mode with unreachable Redis -> HTTP 503 not_ready
    monkeypatch.setenv("STORAGE_BACKEND", "gcs")
    monkeypatch.setenv("GCS_BUCKET_NAME", "")
    monkeypatch.setenv("JOB_DISPATCH_MODE", "celery")
    degraded_app = create_app(settings=PlatformSettings.from_env())
    with TestClient(degraded_app) as client:
        res = client.get("/api/v1/ready")
        assert res.status_code == 503
        data = res.json()["data"]
        assert data["status"] == "not_ready"
        assert data["checks"]["storage"] == "unconfigured"
        assert data["checks"]["redis"] == "unavailable"

    reset_db_cache()
    get_settings.cache_clear()


def test_private_beta_invite_gate_and_cookie_attributes(beta_client: TestClient) -> None:
    denied = beta_client.post(
        "/api/v1/auth/register",
        json={
            "email": "stranger@example.com",
            "password": "StrongPassword123!",
            "full_name": "Uninvited User",
        },
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "INVITE_REQUIRED"

    bad_code = beta_client.post(
        "/api/v1/auth/register",
        json={
            "email": "stranger@example.com",
            "password": "StrongPassword123!",
            "full_name": "Wrong Code User",
            "invite_code": "INVALID-CODE",
        },
    )
    assert bad_code.status_code == 403
    assert bad_code.json()["error"]["code"] == "INVITE_REQUIRED"

    valid_code_reg = beta_client.post(
        "/api/v1/auth/register",
        json={
            "email": "beta.tester@example.com",
            "password": "StrongPassword123!",
            "full_name": "Beta Tester",
            "invite_code": "BETA-ALPHA-2026",
        },
    )
    assert valid_code_reg.status_code == 201
    set_cookie_headers = valid_code_reg.headers.get_list("set-cookie")
    joined_cookies = "; ".join(set_cookie_headers).lower()
    assert "domain=.codemind.test" in joined_cookies
    assert "samesite=strict" in joined_cookies
    assert "secure" in joined_cookies

    allowlist_reg = beta_client.post(
        "/api/v1/auth/register",
        json={
            "email": "Advisor@University.EDU",
            "password": "StrongPassword123!",
            "full_name": "Thesis Advisor",
        },
    )
    assert allowlist_reg.status_code == 201


def test_json_logging_formatter_emits_cloud_logging_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging(level="INFO", log_format="json")
    try:
        test_logger = logging.getLogger("codemind.phase11.test")
        test_logger.info("readiness probe ok")
        captured = capsys.readouterr()
        last_line = [line for line in captured.out.strip().splitlines() if line][-1]
        parsed = json.loads(last_line)
        assert parsed["severity"] == "INFO"
        assert parsed["logger"] == "codemind.phase11.test"
        assert parsed["message"] == "readiness probe ok"
        assert "timestamp" in parsed
    finally:
        configure_logging(level="INFO", log_format="text")
