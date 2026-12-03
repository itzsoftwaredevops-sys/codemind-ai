"""Phase 9 readiness tests: empirical RQ1-RQ3 benchmarks and production security invariants."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from codemind_api.config import PlatformSettings, get_settings
from codemind_api.database import reset_db_cache
from codemind_api.main import create_app
from fastapi.testclient import TestClient

from scripts.run_benchmarks import run_all_benchmarks


@pytest.fixture()
def prod_security_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "phase9_prod_test.db"
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{db_file.as_posix()}"

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEV_EXPOSE_AUTH_TOKENS", "true")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(storage_dir))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase9-production-jwt-secret-key-32b")
    monkeypatch.setenv("APP_ENCRYPTION_KEY", "phase9-production-encryption-key-32b")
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

    settings = PlatformSettings.from_env()
    assert settings.can_expose_dev_tokens is False
    app = create_app(settings=settings)
    with TestClient(app) as client:
        yield client

    reset_db_cache()
    get_settings.cache_clear()


def test_phase9_empirical_benchmark_suite_meets_accuracy_and_grounding_gates() -> None:
    payload = run_all_benchmarks()
    agg = payload["aggregate_micro"]

    assert len(payload["benchmarks"]) == 3
    assert agg["rq1_architecture_edges"]["f1"] >= 0.90
    assert agg["rq1_api_endpoints"]["f1"] >= 0.90
    assert agg["rq1_db_relationships"]["f1"] >= 0.90
    assert agg["rq2_security_findings_custom_rules"]["f1"] >= 0.90

    for entry in payload["benchmarks"]:
        assert entry["rq3_ai_grounding"]["citation_validity_rate"] == 1.0
        assert entry["rq3_ai_grounding"]["hallucinated_citation_rejected"] is True
        assert entry["artifacts_generated"]["report_sections"] == 13
        assert entry["artifacts_generated"]["pdf_bytes"] > 1000


def test_phase9_production_token_suppression_and_health(
    prod_security_client: TestClient,
) -> None:
    health = prod_security_client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["data"]["phase"] == "phase9"

    # Even if DEV_EXPOSE_AUTH_TOKENS=true, APP_ENV=production never exposes dev verification tokens
    reg = prod_security_client.post(
        "/api/v1/auth/register",
        json={
            "email": "prod_hardening@codemind.dev",
            "password": "StrongPassword!999",
            "full_name": "Prod Auditor",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["data"].get("dev_verification_token") is None
