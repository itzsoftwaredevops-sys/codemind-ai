"""Integration tests for Phase 7 recommendations, change-impact, and roadmap API."""

from __future__ import annotations

import io
import textwrap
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
def phase7_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "phase7_test.db"
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{db_file.as_posix()}"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(storage_dir))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase7-integration-jwt-secret-key-32b")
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


def _setup_user_project(
    client: TestClient, *, email: str
) -> tuple[dict[str, str], str]:
    client.cookies.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "SecurePass!123", "full_name": "Modernizer"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['data']['access_token']}"}
    ws_id = str(client.get("/api/v1/workspaces", headers=headers).json()["data"][0]["id"])
    proj = client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        headers=headers,
        json={"name": "Orders Modernization"},
    )
    assert proj.status_code == 201
    return headers, str(proj.json()["data"]["id"])


def _orders_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "orders/src/core/pricing.py",
            textwrap.dedent(
                '''\
                def compute_tiered_discount(
                    amount: float, vip: bool, tier: str, region: str
                ) -> float:
                    if amount > 500:
                        if vip:
                            if tier == "PLATINUM":
                                if region == "EU":
                                    return amount * 0.7
                                return amount * 0.75
                            return amount * 0.85
                        elif region == "US":
                            return amount * 0.9
                    elif amount > 100:
                        if vip or tier == "GOLD":
                            return amount * 0.95
                    elif amount <= 0:
                        return 0.0
                    return amount
                '''
            ),
        )
        zf.writestr(
            "orders/src/services/checkout.py",
            (
                "from src.core.pricing import compute_tiered_discount\n\n"
                "def calculate_checkout(amount: float) -> float:\n"
                "    return compute_tiered_discount(amount, True, 'PLATINUM', 'EU')\n"
            ),
        )
        zf.writestr(
            "orders/src/routers/orders.py",
            (
                "from fastapi import APIRouter\n"
                "from src.services.checkout import calculate_checkout\n\n"
                'router = APIRouter(prefix="/orders")\n\n'
                '@router.post("")\n'
                "def submit_order(amount: float) -> dict:\n"
                '    return {"total": calculate_checkout(amount)}\n'
            ),
        )
    return buf.getvalue()


def test_phase7_recommendations_impact_roadmap_and_isolation(
    phase7_client: TestClient,
) -> None:
    headers_a, proj_a = _setup_user_project(phase7_client, email="mod_a@codemind.dev")
    headers_b, _ = _setup_user_project(phase7_client, email="mod_b@codemind.dev")

    upload = phase7_client.post(
        f"/api/v1/projects/{proj_a}/repositories/upload",
        headers=headers_a,
        files={"file": ("orders.zip", _orders_zip(), "application/zip")},
    )
    assert upload.status_code == 202
    run_id = upload.json()["data"]["analysis_run"]["id"]

    run_detail = phase7_client.get(f"/api/v1/analysis-runs/{run_id}", headers=headers_a).json()[
        "data"
    ]
    assert run_detail["status"] == "COMPLETED"
    assert run_detail["coverage_summary"]["recommendations"]["roadmap_waves"] == 4

    ref_res = phase7_client.get(
        f"/api/v1/analysis-runs/{run_id}/recommendations/refactoring",
        headers=headers_a,
    )
    assert ref_res.status_code == 200
    ref_data = ref_res.json()["data"]
    assert ref_data["total"] >= 1
    assert any(item["category"] == "COMPLEXITY_DECOMPOSITION" for item in ref_data["items"])

    filtered_ref = phase7_client.get(
        f"/api/v1/analysis-runs/{run_id}/recommendations/refactoring?category=COMPLEXITY_DECOMPOSITION",
        headers=headers_a,
    )
    assert filtered_ref.status_code == 200
    assert all(
        item["category"] == "COMPLEXITY_DECOMPOSITION"
        for item in filtered_ref.json()["data"]["items"]
    )

    test_res = phase7_client.get(
        f"/api/v1/analysis-runs/{run_id}/recommendations/testing",
        headers=headers_a,
    )
    assert test_res.status_code == 200
    test_data = test_res.json()["data"]
    assert test_data["total"] >= 1
    assert any(
        item["target_symbol"] == "compute_tiered_discount"
        and "import pytest" in item["scaffold_code"]
        for item in test_data["items"]
    )

    impact_res = phase7_client.post(
        f"/api/v1/analysis-runs/{run_id}/change-impact",
        headers=headers_a,
        json={"target_file": "src/core/pricing.py", "target_symbol": "compute_tiered_discount"},
    )
    assert impact_res.status_code == 200
    impact = impact_res.json()["data"]
    assert impact["direct_dependents"] == ["src/services/checkout.py"]
    assert impact["transitive_dependents"] == ["src/routers/orders.py"]
    assert any(ep["route_path"] == "/orders" for ep in impact["impacted_endpoints"])

    missing_res = phase7_client.post(
        f"/api/v1/analysis-runs/{run_id}/change-impact",
        headers=headers_a,
        json={"target_file": "src/nonexistent/file.py"},
    )
    assert missing_res.status_code == 404
    assert missing_res.json()["error"]["code"] == "TARGET_FILE_NOT_FOUND"

    roadmap_res = phase7_client.get(
        f"/api/v1/analysis-runs/{run_id}/recommendations/roadmap",
        headers=headers_a,
    )
    assert roadmap_res.status_code == 200
    roadmap = roadmap_res.json()["data"]
    assert roadmap["is_estimate"] is True
    assert len(roadmap["waves"]) == 4

    # Cross-tenant isolation check
    assert (
        phase7_client.get(
            f"/api/v1/analysis-runs/{run_id}/recommendations/refactoring",
            headers=headers_b,
        ).status_code
        == 403
    )
    assert (
        phase7_client.get(
            f"/api/v1/analysis-runs/{run_id}/recommendations/testing",
            headers=headers_b,
        ).status_code
        == 403
    )
    assert (
        phase7_client.post(
            f"/api/v1/analysis-runs/{run_id}/change-impact",
            headers=headers_b,
            json={"target_file": "src/core/pricing.py"},
        ).status_code
        == 403
    )
    assert (
        phase7_client.get(
            f"/api/v1/analysis-runs/{run_id}/recommendations/roadmap",
            headers=headers_b,
        ).status_code
        == 403
    )
