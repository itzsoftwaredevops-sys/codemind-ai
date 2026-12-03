"""Phase 10 security, resilience, and worker retry idempotency verification tests."""

from __future__ import annotations

import io
import uuid
import zipfile
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from analysis_core.ingestion.archive import ArchiveLimits
from codemind_api.config import PlatformSettings, get_settings
from codemind_api.database import get_session_factory, reset_db_cache
from codemind_api.main import create_app
from codemind_api.models import (
    AnalysisJob,
    AnalysisJobStage,
    AnalysisRun,
    AnalysisRunStatus,
    ArchitectureNode,
    AssessmentReport,
    DependencyRecord,
    Repository,
    RepositoryFile,
)
from codemind_worker.ingestion_pipeline import execute_ingestion_run
from fastapi.testclient import TestClient


@pytest.fixture()
def phase10_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[tuple[TestClient, PlatformSettings, Path], None, None]:
    db_file = tmp_path / "phase10_hardening.db"
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{db_file.as_posix()}"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DEV_EXPOSE_AUTH_TOKENS", "true")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(storage_dir))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase10-hardening-jwt-secret-key-32b")
    monkeypatch.setenv("APP_ENCRYPTION_KEY", "phase10-hardening-encryption-key-32b")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("AUTH_RESET_MAX_ATTEMPTS", "2")
    monkeypatch.setenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60")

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

    @app.get("/api/v1/_test/boom")
    def _boom() -> None:
        raise RuntimeError("sensitive internal traceback text")

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, settings, storage_dir

    reset_db_cache()
    get_settings.cache_clear()


def test_global_500_envelope_and_auth_rate_limiting(
    phase10_env: tuple[TestClient, PlatformSettings, Path],
) -> None:
    client, _, _ = phase10_env

    boom = client.get("/api/v1/_test/boom")
    assert boom.status_code == 500
    boom_json = boom.json()
    assert boom_json["success"] is False
    assert boom_json["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "sensitive internal traceback" not in boom.text

    # Password reset endpoint configured with AUTH_RESET_MAX_ATTEMPTS=2
    r1 = client.post("/api/v1/auth/password-reset/request", json={"email": "a@example.com"})
    r2 = client.post("/api/v1/auth/password-reset/request", json={"email": "b@example.com"})
    r3 = client.post("/api/v1/auth/password-reset/request", json={"email": "c@example.com"})
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
    assert r3.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
    assert int(r3.headers["Retry-After"]) >= 1


def test_ai_config_rejects_malicious_model_name(
    phase10_env: tuple[TestClient, PlatformSettings, Path],
) -> None:
    client, _, _ = phase10_env
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "model_guard@codemind.dev",
            "password": "StrongPassword!123",
            "full_name": "Model Guard",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    ws_list = client.get("/api/v1/workspaces", headers=headers)
    assert ws_list.status_code == 200
    ws_id = ws_list.json()["data"][0]["id"]

    bad_cfg = client.put(
        f"/api/v1/workspaces/{ws_id}/ai-config",
        headers=headers,
        json={
            "allow_code_egress": True,
            "provider": "GEMINI",
            "model_name": "../../projects/evil:generateContent",
            "is_enabled": True,
        },
    )
    assert bad_cfg.status_code == 422
    assert bad_cfg.json()["error"]["code"] == "AI_INVALID_MODEL"


def test_worker_pipeline_retry_idempotency_and_stage_failure_attribution(
    phase10_env: tuple[TestClient, PlatformSettings, Path],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    client, settings, storage_dir = phase10_env
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "worker_retry@codemind.dev",
            "password": "StrongPassword!123",
            "full_name": "Retry Tester",
        },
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
        json={"name": "RetryRepo", "slug": "retry-repo"},
    )
    assert proj.status_code == 201
    project_id = proj.json()["data"]["id"]

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("demo/requirements.txt", b"fastapi>=0.115\n")
        zf.writestr("demo/main.py", b"def hello(name: str) -> str:\n    return f'hi {name}'\n")
        zf.writestr("demo/helper.py", b"from main import hello\n\nmsg = hello('world')\n")
    zip_path = tmp_path / "retry_upload.zip"
    zip_path.write_bytes(buf.getvalue())

    up = client.post(
        f"/api/v1/projects/{project_id}/repositories/upload",
        headers=headers,
        files={"file": ("retry_upload.zip", zip_path.read_bytes(), "application/zip")},
    )
    assert up.status_code == 202
    run_id = uuid.UUID(up.json()["data"]["analysis_run"]["id"])
    repo_id = uuid.UUID(up.json()["data"]["repository"]["id"])

    # Simulate transient failure in PARSE stage on a re-run
    from codemind_worker import ingestion_pipeline as pipeline_mod

    def _boom_static(*args: object, **kwargs: object) -> object:
        raise RuntimeError("transient parser crash")

    monkeypatch.setattr(pipeline_mod, "run_static_analysis", _boom_static)
    db = get_session_factory()()
    try:
        with pytest.raises(RuntimeError, match="transient parser crash"):
            execute_ingestion_run(
                db,
                run_id=run_id,
                archive_path=None,
                storage_root=storage_dir,
                limits=ArchiveLimits(max_upload_bytes=10_000_000, max_extracted_bytes=50_000_000),
                celery_task_id="retry-attempt-1",
            )

        parse_job = (
            db.query(AnalysisJob)
            .filter(
                AnalysisJob.analysis_run_id == run_id,
                AnalysisJob.stage == AnalysisJobStage.PARSE.value,
            )
            .one()
        )
        ingest_job = (
            db.query(AnalysisJob)
            .filter(
                AnalysisJob.analysis_run_id == run_id,
                AnalysisJob.stage == AnalysisJobStage.INGEST.value,
            )
            .one()
        )
        assert parse_job.status == "FAILED"
        assert "transient parser crash" in (parse_job.error_message or "")
        assert ingest_job.status == "COMPLETED"
    finally:
        db.close()

    # Restore static analysis and run successful retry
    monkeypatch.undo()
    db2 = get_session_factory()()
    try:
        execute_ingestion_run(
            db2,
            run_id=run_id,
            archive_path=zip_path,  # even if unlinked later, re-run stays idempotent
            storage_root=storage_dir,
            limits=ArchiveLimits(max_upload_bytes=10_000_000, max_extracted_bytes=50_000_000),
            celery_task_id="retry-attempt-2",
        )
        run = db2.get(AnalysisRun, run_id)
        repo = db2.get(Repository, repo_id)
        assert run is not None and run.status == AnalysisRunStatus.COMPLETED.value
        assert repo is not None
        file_count = (
            db2.query(RepositoryFile).filter(RepositoryFile.analysis_run_id == run_id).count()
        )
        node_count = (
            db2.query(ArchitectureNode)
            .filter(ArchitectureNode.analysis_run_id == run_id)
            .count()
        )
        dep_count = (
            db2.query(DependencyRecord)
            .filter(DependencyRecord.analysis_run_id == run_id)
            .count()
        )
        report_count = (
            db2.query(AssessmentReport)
            .filter(AssessmentReport.analysis_run_id == run_id)
            .count()
        )
        assert file_count == 3
        assert node_count == 2
        assert dep_count >= 1
        assert report_count == 1
        assert (
            db2.query(AnalysisJob)
            .filter(
                AnalysisJob.analysis_run_id == run_id,
                AnalysisJob.stage == AnalysisJobStage.INGEST.value,
            )
            .one()
            .attempts
            == 3
        )
    finally:
        db2.close()
