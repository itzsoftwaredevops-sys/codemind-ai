"""Integration tests for Phase 3 static analysis persistence, endpoints, and RBAC."""

from __future__ import annotations

import io
import zipfile
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from codemind_api.config import PlatformSettings, get_settings
from codemind_api.database import reset_db_cache
from codemind_api.main import create_app
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


@pytest.fixture()
def phase3_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "phase3_test.db"
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{db_file.as_posix()}"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(storage_dir))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase3-integration-jwt-secret-key-32b")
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
    app = create_app(settings=settings)
    with TestClient(app) as client:
        yield client

    reset_db_cache()
    get_settings.cache_clear()


def _zip_directory(directory: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(directory.rglob("*")):
            if file_path.is_file():
                rel = file_path.relative_to(directory).as_posix()
                zf.write(file_path, arcname=f"{directory.name}/{rel}")
    return buf.getvalue()


def _create_user_and_project(
    client: TestClient,
    *,
    email: str,
) -> tuple[dict[str, str], str]:
    client.cookies.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "SecurePass!123", "full_name": "Static Analyst"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['data']['access_token']}"}
    ws_id = client.get("/api/v1/workspaces", headers=headers).json()["data"][0]["id"]
    proj = client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        headers=headers,
        json={"name": "Analysis Target"},
    )
    assert proj.status_code == 201
    return headers, str(proj.json()["data"]["id"])


def test_phase3_static_analysis_end_to_end_and_tenant_isolation(
    phase3_client: TestClient,
) -> None:
    headers_a, project_a = _create_user_and_project(
        phase3_client, email="analyst_a@codemind.dev"
    )
    headers_b, _ = _create_user_and_project(
        phase3_client, email="analyst_b@codemind.dev"
    )

    zip_bytes = _zip_directory(FIXTURES_DIR / "python_sample")
    upload = phase3_client.post(
        f"/api/v1/projects/{project_a}/repositories/upload",
        headers=headers_a,
        files={"file": ("python_sample.zip", zip_bytes, "application/zip")},
    )
    assert upload.status_code == 202, upload.text
    run_id = upload.json()["data"]["analysis_run"]["id"]

    run_res = phase3_client.get(f"/api/v1/analysis-runs/{run_id}", headers=headers_a)
    assert run_res.status_code == 200
    run_data = run_res.json()["data"]
    assert run_data["status"] == "COMPLETED", run_data.get("error_message")
    stages = {j["stage"]: j for j in run_data["jobs"]}
    assert stages["INGEST"]["status"] == "COMPLETED"
    assert stages["PARSE"]["status"] == "COMPLETED"
    assert stages["PARSE"]["progress_pct"] == 100

    # Dependencies endpoint returns declared packages, internal edges with evidence, and cycles
    deps_res = phase3_client.get(
        f"/api/v1/analysis-runs/{run_id}/dependencies", headers=headers_a
    )
    assert deps_res.status_code == 200
    deps_data = deps_res.json()["data"]
    assert len(deps_data["declared_dependencies"]) == 2
    assert len(deps_data["nodes"]) == 4
    assert len(deps_data["edges"]) >= 4
    assert len(deps_data["circular_dependencies"]) >= 1
    assert all(edge["evidence_file"] and edge["evidence_line"] >= 1 for edge in deps_data["edges"])
    assert len(deps_data["coupling_hotspots"]) >= 1

    # Quality endpoint returns REPO heuristic + FILE/FUNCTION measured metrics
    qual_res = phase3_client.get(
        f"/api/v1/analysis-runs/{run_id}/quality", headers=headers_a
    )
    assert qual_res.status_code == 200
    qual_data = qual_res.json()["data"]
    assert qual_data["repo_metric"]["metric_kind"] == "HEURISTIC"
    assert len(qual_data["file_metrics"]) == 4
    assert all(fm["metric_kind"] == "MEASURED" for fm in qual_data["file_metrics"])
    assert any(
        fn["symbol_name"] == "calculate_invoice_total" and fn["cyclomatic_complexity"] >= 7
        for fn in qual_data["function_hotspots"]
    )

    # Cross-tenant isolation enforced
    assert (
        phase3_client.get(
            f"/api/v1/analysis-runs/{run_id}/dependencies", headers=headers_b
        ).status_code
        == 403
    )
    assert (
        phase3_client.get(
            f"/api/v1/analysis-runs/{run_id}/quality", headers=headers_b
        ).status_code
        == 403
    )
