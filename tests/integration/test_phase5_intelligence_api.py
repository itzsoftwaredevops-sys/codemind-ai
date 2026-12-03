"""Integration tests for Phase 5 architecture, API intelligence, and DB schema endpoints."""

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
def phase5_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "phase5_test.db"
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{db_file.as_posix()}"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(storage_dir))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase5-integration-jwt-secret-key-32b")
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
) -> tuple[dict[str, str], str]:
    client.cookies.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "SecurePass!123", "full_name": "Architect"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['data']['access_token']}"}
    ws_id = client.get("/api/v1/workspaces", headers=headers).json()["data"][0]["id"]
    proj = client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        headers=headers,
        json={"name": "Fullstack App"},
    )
    assert proj.status_code == 201
    return headers, str(proj.json()["data"]["id"])


def _fullstack_repo_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "demo/src/models/entities.py",
            (
                "from sqlalchemy import ForeignKey\n"
                "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n"
                "class Base(DeclarativeBase): pass\n"
                "class Account(Base):\n"
                '    __tablename__ = "accounts"\n'
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "class Payment(Base):\n"
                '    __tablename__ = "payments"\n'
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                '    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))\n'
                "class Receipt(Base):\n"
                '    __tablename__ = "receipts"\n'
                "    id: Mapped[int] = mapped_column(primary_key=True)\n"
                "    payment_id: Mapped[int] = mapped_column(nullable=False)\n"
            ),
        )
        zf.writestr(
            "demo/src/routers/payments.py",
            (
                "from fastapi import APIRouter, Depends\n"
                "from src.models.entities import Payment\n"
                'router = APIRouter(prefix="/payments")\n'
                "def get_current_user(): pass\n"
                '@router.get("/{payment_id}")\n'
                "def get_payment(payment_id: int, user=Depends(get_current_user)) -> dict:\n"
                "    return {'id': payment_id}\n"
            ),
        )
    return buf.getvalue()


def test_phase5_architecture_api_and_db_endpoints_and_isolation(
    phase5_client: TestClient,
) -> None:
    headers_a, project_a = _create_user_and_project(phase5_client, email="arch_a@codemind.dev")
    headers_b, _ = _create_user_and_project(phase5_client, email="arch_b@codemind.dev")

    upload = phase5_client.post(
        f"/api/v1/projects/{project_a}/repositories/upload",
        headers=headers_a,
        files={"file": ("fullstack.zip", _fullstack_repo_zip(), "application/zip")},
    )
    assert upload.status_code == 202
    run_id = upload.json()["data"]["analysis_run"]["id"]

    run_detail = phase5_client.get(f"/api/v1/analysis-runs/{run_id}", headers=headers_a).json()[
        "data"
    ]
    assert run_detail["status"] == "COMPLETED", run_detail.get("error_message")
    stages = {j["stage"]: j for j in run_detail["jobs"]}
    assert stages["API_DB"]["status"] == "COMPLETED"

    # Architecture endpoint
    arch_res = phase5_client.get(
        f"/api/v1/analysis-runs/{run_id}/architecture", headers=headers_a
    )
    assert arch_res.status_code == 200
    arch_data = arch_res.json()["data"]
    assert len(arch_data["nodes"]) == 2
    assert len(arch_data["edges"]) == 1
    assert arch_data["edges"][0]["evidence_file"] == "src/routers/payments.py"

    # API endpoints & exports
    api_res = phase5_client.get(
        f"/api/v1/analysis-runs/{run_id}/api-endpoints", headers=headers_a
    )
    assert api_res.status_code == 200
    api_data = api_res.json()["data"]
    assert len(api_data["endpoints"]) == 1
    ep = api_data["endpoints"][0]
    assert ep["http_method"] == "GET"
    assert ep["route_path"] == "/payments/{payment_id}"
    assert ep["auth_detected"] is True
    assert ep["confidence"] >= 0.9

    openapi_dl = phase5_client.get(
        f"/api/v1/analysis-runs/{run_id}/api-endpoints/export?format=openapi",
        headers=headers_a,
    )
    assert openapi_dl.status_code == 200
    assert "/payments/{payment_id}" in openapi_dl.json()["paths"]

    md_dl = phase5_client.get(
        f"/api/v1/analysis-runs/{run_id}/api-endpoints/export?format=markdown",
        headers=headers_a,
    )
    assert md_dl.status_code == 200
    assert "/payments/{payment_id}" in md_dl.text

    # Database schema endpoint (distinguishes declared vs inferred)
    db_res = phase5_client.get(
        f"/api/v1/analysis-runs/{run_id}/database-schema", headers=headers_a
    )
    assert db_res.status_code == 200
    db_data = db_res.json()["data"]
    assert len(db_data["entities"]) == 3
    assert db_data["declared_count"] == 1
    assert db_data["inferred_count"] == 1

    # Tenant isolation
    assert (
        phase5_client.get(
            f"/api/v1/analysis-runs/{run_id}/architecture", headers=headers_b
        ).status_code
        == 403
    )
    assert (
        phase5_client.get(
            f"/api/v1/analysis-runs/{run_id}/api-endpoints", headers=headers_b
        ).status_code
        == 403
    )
    assert (
        phase5_client.get(
            f"/api/v1/analysis-runs/{run_id}/database-schema", headers=headers_b
        ).status_code
        == 403
    )
