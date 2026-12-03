"""Integration tests for Phase 4 security findings, triage RBAC, and technical debt."""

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


@pytest.fixture()
def phase4_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "phase4_test.db"
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{db_file.as_posix()}"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(storage_dir))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase4-integration-jwt-secret-key-32b")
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


def _register_and_get_workspace(
    client: TestClient,
    *,
    email: str,
) -> tuple[dict[str, str], str]:
    client.cookies.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "SecurePass!123", "full_name": "Sec Engineer"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['data']['access_token']}"}
    ws_id = client.get("/api/v1/workspaces", headers=headers).json()["data"][0]["id"]
    return headers, str(ws_id)


def _vulnerable_repo_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "sec-demo/pyproject.toml",
            '[project]\nname = "sec-demo"\ndependencies = ["fastapi"]\n',
        )
        zf.writestr(
            "sec-demo/app.py",
            (
                'import subprocess\n'
                'SECRET_TOKEN = "ghp_1234567890abcdefSecretToken99"\n'
                'def dangerous(cmd: str) -> None:\n'
                '    subprocess.run(cmd, shell=True)\n'
            ),
        )
    return buf.getvalue()


def test_phase4_security_scan_triage_rbac_and_technical_debt(
    phase4_client: TestClient,
) -> None:
    headers_owner, ws_id = _register_and_get_workspace(
        phase4_client, email="owner_p4@codemind.dev"
    )
    headers_viewer, _ = _register_and_get_workspace(
        phase4_client, email="viewer_p4@codemind.dev"
    )
    headers_outsider, _ = _register_and_get_workspace(
        phase4_client, email="outsider_p4@codemind.dev"
    )

    # Add viewer to owner's workspace
    add_res = phase4_client.post(
        f"/api/v1/workspaces/{ws_id}/members",
        headers=headers_owner,
        json={"email": "viewer_p4@codemind.dev", "role": "VIEWER"},
    )
    assert add_res.status_code == 201

    proj = phase4_client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        headers=headers_owner,
        json={"name": "Security Audit Project"},
    )
    assert proj.status_code == 201
    project_id = proj.json()["data"]["id"]

    upload = phase4_client.post(
        f"/api/v1/projects/{project_id}/repositories/upload",
        headers=headers_owner,
        files={"file": ("sec-demo.zip", _vulnerable_repo_zip(), "application/zip")},
    )
    assert upload.status_code == 202
    run_id = upload.json()["data"]["analysis_run"]["id"]

    run_detail = phase4_client.get(
        f"/api/v1/analysis-runs/{run_id}", headers=headers_owner
    ).json()["data"]
    assert run_detail["status"] == "COMPLETED", run_detail.get("error_message")
    stages = {j["stage"]: j for j in run_detail["jobs"]}
    assert stages["SECURITY"]["status"] == "COMPLETED"

    # Security findings + scanner coverage visible
    sec_res = phase4_client.get(
        f"/api/v1/analysis-runs/{run_id}/security", headers=headers_owner
    )
    assert sec_res.status_code == 200
    sec_data = sec_res.json()["data"]
    scanners = {s["scanner"]: s for s in sec_data["scanners"]}
    assert set(scanners) == {"SEMGREP", "OSV_SCANNER", "CUSTOM_RULE"}
    assert scanners["CUSTOM_RULE"]["status"] == "EXECUTED"

    findings = sec_data["findings"]
    assert len(findings) >= 2
    for f in findings:
        assert "1234567890abcdefSecretToken99" not in f["evidence_snippet_redacted"]

    first_finding_id = findings[0]["id"]

    # VIEWER can read security & debt, cannot dismiss finding
    assert (
        phase4_client.get(
            f"/api/v1/analysis-runs/{run_id}/security", headers=headers_viewer
        ).status_code
        == 200
    )
    assert (
        phase4_client.patch(
            f"/api/v1/security-findings/{first_finding_id}",
            headers=headers_viewer,
            json={"verification_status": "FALSE_POSITIVE"},
        ).status_code
        == 403
    )

    # Owner/Developer can triage finding as FALSE_POSITIVE
    triage = phase4_client.patch(
        f"/api/v1/security-findings/{first_finding_id}",
        headers=headers_owner,
        json={"verification_status": "FALSE_POSITIVE"},
    )
    assert triage.status_code == 200
    assert triage.json()["data"]["verification_status"] == "FALSE_POSITIVE"

    # Technical debt register returns prioritized items with effort estimates
    debt_res = phase4_client.get(
        f"/api/v1/analysis-runs/{run_id}/technical-debt", headers=headers_owner
    )
    assert debt_res.status_code == 200
    debt_data = debt_res.json()["data"]
    assert len(debt_data["items"]) >= 2
    assert all(item["is_estimate"] is True for item in debt_data["items"])

    # Outsider cannot access security or debt endpoints
    assert (
        phase4_client.get(
            f"/api/v1/analysis-runs/{run_id}/security", headers=headers_outsider
        ).status_code
        == 403
    )
    assert (
        phase4_client.get(
            f"/api/v1/analysis-runs/{run_id}/technical-debt", headers=headers_outsider
        ).status_code
        == 403
    )
    assert (
        phase4_client.patch(
            f"/api/v1/security-findings/{first_finding_id}",
            headers=headers_outsider,
            json={"verification_status": "DISMISSED"},
        ).status_code
        == 403
    )
