"""Integration tests for Phase 2 repository ingestion, explorer, and tenant isolation."""

from __future__ import annotations

import io
import json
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
def phase2_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "phase2_test.db"
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{db_file.as_posix()}"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(storage_dir))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase2-integration-jwt-secret-key-32b")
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


def _create_user_and_project(
    client: TestClient,
    *,
    email: str,
    project_name: str,
) -> tuple[dict[str, str], str]:
    client.cookies.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "SecurePass!123", "full_name": "Engineer"},
    )
    assert reg.status_code == 201
    token = reg.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_list = client.get("/api/v1/workspaces", headers=headers)
    assert ws_list.status_code == 200
    ws_id = ws_list.json()["data"][0]["id"]

    proj = client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        headers=headers,
        json={"name": project_name},
    )
    assert proj.status_code == 201
    return headers, str(proj.json()["data"]["id"])


def _build_sample_repo_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "demo-repo/pyproject.toml",
            '[project]\nname = "demo"\ndependencies = ["fastapi"]\n',
        )
        zf.writestr(
            "demo-repo/app/server.py",
            "from fastapi import FastAPI\napp = FastAPI()\n",
        )
        zf.writestr(
            "demo-repo/web/package.json",
            json.dumps({"dependencies": {"next": "15.0.0", "react": "19.0.0"}}),
        )
        zf.writestr(
            "demo-repo/web/index.ts",
            "export const ready: boolean = true;\n",
        )
        zf.writestr("demo-repo/node_modules/ignored/dep.js", "console.log('ignore');\n")
        zf.writestr("demo-repo/assets/logo.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00")
    return buf.getvalue()


def test_zip_upload_indexing_explorer_and_tenant_isolation(phase2_client: TestClient) -> None:
    headers_a, project_a = _create_user_and_project(
        phase2_client,
        email="owner_p2@codemind.dev",
        project_name="Analyzed Service",
    )
    headers_b, _ = _create_user_and_project(
        phase2_client,
        email="other_p2@codemind.dev",
        project_name="Other Tenant Project",
    )

    zip_bytes = _build_sample_repo_zip()
    upload = phase2_client.post(
        f"/api/v1/projects/{project_a}/repositories/upload",
        headers=headers_a,
        files={"file": ("demo-repo.zip", zip_bytes, "application/zip")},
        data={"name": "Demo Service"},
    )
    assert upload.status_code == 202, upload.text
    repo_id = upload.json()["data"]["repository"]["id"]
    run_id = upload.json()["data"]["analysis_run"]["id"]

    # BackgroundTasks completes inside TestClient request lifecycle; inspect run state
    run_res = phase2_client.get(f"/api/v1/analysis-runs/{run_id}", headers=headers_a)
    assert run_res.status_code == 200
    run_data = run_res.json()["data"]
    assert run_data["status"] == "COMPLETED", run_data.get("error_message")
    assert run_data["jobs"][0]["status"] == "COMPLETED"
    assert run_data["jobs"][0]["progress_pct"] == 100

    langs = {item["language"]: item for item in run_data["detected_languages"]}
    assert "Python" in langs
    assert "TypeScript" in langs
    assert "FastAPI" in langs["Python"]["frameworks"]
    assert "Next.js" in langs["TypeScript"]["frameworks"]
    assert "pyproject.toml" in run_data["coverage_summary"]["manifests"]

    # Explorer file tree & content preview
    tree_res = phase2_client.get(f"/api/v1/repositories/{repo_id}/tree", headers=headers_a)
    assert tree_res.status_code == 200
    files = tree_res.json()["data"]
    paths = {f["path"]: f for f in files}
    assert "app/server.py" in paths
    assert "web/index.ts" in paths
    assert "node_modules/ignored/dep.js" not in paths

    py_file_id = paths["app/server.py"]["id"]
    content_res = phase2_client.get(
        f"/api/v1/repositories/{repo_id}/files/{py_file_id}/content",
        headers=headers_a,
    )
    assert content_res.status_code == 200
    assert "FastAPI" in content_res.json()["data"]["content"]

    png_file_id = paths["assets/logo.png"]["id"]
    bin_res = phase2_client.get(
        f"/api/v1/repositories/{repo_id}/files/{png_file_id}/content",
        headers=headers_a,
    )
    assert bin_res.status_code == 400
    assert bin_res.json()["error"]["code"] == "BINARY_FILE_PREVIEW_UNSUPPORTED"

    # Re-analyze stored snapshot
    re_res = phase2_client.post(f"/api/v1/repositories/{repo_id}/analyze", headers=headers_a)
    assert re_res.status_code == 202
    re_run_id = re_res.json()["data"]["id"]
    assert re_run_id != run_id
    re_check = phase2_client.get(f"/api/v1/analysis-runs/{re_run_id}", headers=headers_a)
    assert re_check.json()["data"]["status"] == "COMPLETED"

    # Cross-tenant isolation on all Phase 2 endpoints
    assert (
        phase2_client.get(
            f"/api/v1/projects/{project_a}/repositories",
            headers=headers_b,
        ).status_code
        == 403
    )
    assert (
        phase2_client.get(f"/api/v1/repositories/{repo_id}", headers=headers_b).status_code == 403
    )
    assert (
        phase2_client.get(f"/api/v1/repositories/{repo_id}/tree", headers=headers_b).status_code
        == 403
    )
    assert (
        phase2_client.get(
            f"/api/v1/repositories/{repo_id}/files/{py_file_id}/content",
            headers=headers_b,
        ).status_code
        == 403
    )
    assert (
        phase2_client.get(f"/api/v1/analysis-runs/{run_id}", headers=headers_b).status_code
        == 403
    )


def test_malicious_and_invalid_zip_uploads_handled_safely(phase2_client: TestClient) -> None:
    headers, project_id = _create_user_and_project(
        phase2_client,
        email="sec_p2@codemind.dev",
        project_name="Security Gate Project",
    )

    # Non-zip upload rejected immediately
    bad_ext = phase2_client.post(
        f"/api/v1/projects/{project_id}/repositories/upload",
        headers=headers,
        files={"file": ("script.sh", b"#!/bin/sh\necho hi\n", "text/plain")},
    )
    assert bad_ext.status_code == 400
    assert bad_ext.json()["error"]["code"] == "UNSUPPORTED_ARCHIVE_FORMAT"

    # Zip Slip archive rejected in worker and persisted as FAILED
    slip_buf = io.BytesIO()
    with zipfile.ZipFile(slip_buf, "w") as zf:
        zf.writestr("../../outside.txt", b"pwned")
    slip_res = phase2_client.post(
        f"/api/v1/projects/{project_id}/repositories/upload",
        headers=headers,
        files={"file": ("slip.zip", slip_buf.getvalue(), "application/zip")},
    )
    assert slip_res.status_code == 202
    run_id = slip_res.json()["data"]["analysis_run"]["id"]

    run_detail = phase2_client.get(f"/api/v1/analysis-runs/{run_id}", headers=headers).json()[
        "data"
    ]
    assert run_detail["status"] == "FAILED"
    assert "PATH_TRAVERSAL_DETECTED" in (run_detail["error_message"] or "")
    assert run_detail["jobs"][0]["status"] == "FAILED"
