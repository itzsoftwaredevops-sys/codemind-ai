"""Live PostgreSQL + pgvector + Redis + Celery worker integration tests.

Executed only when RUN_LIVE_INFRA_TESTS=1 (e.g., Linux Docker/CI with real Postgres & Redis).
"""

from __future__ import annotations

import io
import os
import time
import uuid
import zipfile
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from codemind_api.config import PlatformSettings, get_settings
from codemind_api.database import get_session_factory, reset_db_cache
from codemind_api.main import create_app
from codemind_api.models import AnalysisRun, AnalysisRunStatus, CodeEmbedding
from codemind_api.services.ai_service import _load_candidate_embeddings
from fastapi.testclient import TestClient
from sqlalchemy import text

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_LIVE_INFRA_TESTS") != "1",
    reason=(
        "Live PostgreSQL/pgvector, Redis, and Celery services required (RUN_LIVE_INFRA_TESTS=1)."
    ),
)


def test_live_postgres_pgvector_alembic_and_celery_execution(tmp_path: Path) -> None:
    db_url = os.environ["DATABASE_URL"]
    assert db_url.startswith("postgresql")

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
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": f"pg_live_{uuid.uuid4().hex[:8]}@codemind.dev",
                "password": "StrongPassword!123",
                "full_name": "PG Live Tester",
            },
        )
        assert reg.status_code == 201
        headers = {"Authorization": f"Bearer {reg.json()['data']['access_token']}"}
        ws_id = client.get("/api/v1/workspaces", headers=headers).json()["data"][0]["id"]
        proj_id = client.post(
            f"/api/v1/workspaces/{ws_id}/projects",
            headers=headers,
            json={"name": "LiveInfraProj", "slug": f"live-infra-{uuid.uuid4().hex[:6]}"},
        ).json()["data"]["id"]

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("requirements.txt", b"fastapi>=0.115\n")
            zf.writestr(
                "main.py",
                (
                    b"from fastapi import FastAPI\napp = FastAPI()\n"
                    b"@app.get('/ping')\ndef ping():\n    return {'ok': True}\n"
                ),
            )
            zf.writestr(
                "auth_check.py",
                b"def verify_jwt_signature(token: str) -> bool:\n    return bool(token)\n",
            )
        up = client.post(
            f"/api/v1/projects/{proj_id}/repositories/upload",
            headers=headers,
            files={"file": ("live_repo.zip", buf.getvalue(), "application/zip")},
        )
        assert up.status_code == 202
        run_id = uuid.UUID(up.json()["data"]["analysis_run"]["id"])

        # Wait up to 45s for external Celery worker process to finish run via Redis broker
        deadline = time.time() + 45.0
        final_status = ""
        while time.time() < deadline:
            res = client.get(f"/api/v1/analysis-runs/{run_id}", headers=headers)
            assert res.status_code == 200
            final_status = res.json()["data"]["status"]
            if final_status in {AnalysisRunStatus.COMPLETED.value, AnalysisRunStatus.FAILED.value}:
                break
            time.sleep(1.0)
        assert final_status == AnalysisRunStatus.COMPLETED.value

    # Directly verify pgvector extension, embedding count, and SQL <=> cosine distance pushdown
    db = get_session_factory()()
    try:
        ext = db.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector'")).scalar()
        assert ext == "vector"
        run = db.get(AnalysisRun, run_id)
        assert run is not None
        total_emb = db.query(CodeEmbedding).filter(CodeEmbedding.analysis_run_id == run_id).count()
        assert total_emb >= 2
        candidates = _load_candidate_embeddings(
            db,
            workspace_id=uuid.UUID(ws_id),
            analysis_run_id=run_id,
            question="verify_jwt_signature token",
        )
        assert len(candidates) >= 1
        assert any("auth_check.py" in c.file_path for c in candidates)
    finally:
        db.close()
