"""Integration tests for Phase 6 workspace AI privacy policy and Copilot endpoints."""

from __future__ import annotations

import io
import json
import zipfile
from collections.abc import Generator
from pathlib import Path

import httpx
import pytest
from alembic import command
from alembic.config import Config
from codemind_api.config import PlatformSettings, get_settings
from codemind_api.database import reset_db_cache
from codemind_api.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture()
def phase6_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "phase6_test.db"
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{db_file.as_posix()}"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(storage_dir))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase6-integration-jwt-secret-key-32b")
    monkeypatch.setenv("APP_ENCRYPTION_KEY", "phase6-encryption-secret-key-for-fernet-32b")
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


def _register_and_project(
    client: TestClient,
    *,
    email: str,
) -> tuple[dict[str, str], str, str]:
    client.cookies.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "SecurePass!123", "full_name": "Copilot User"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['data']['access_token']}"}
    ws_id = str(client.get("/api/v1/workspaces", headers=headers).json()["data"][0]["id"])
    proj = client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        headers=headers,
        json={"name": "Copilot Repo"},
    )
    assert proj.status_code == 201
    return headers, ws_id, str(proj.json()["data"]["id"])


def _sample_repo_zip() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "demo/src/billing.py",
            (
                "def calculate_invoice_total(subtotal: float, tax_rate: float) -> float:\n"
                '    """Compute final invoice amount including tax."""\n'
                "    return round(subtotal * (1.0 + tax_rate), 2)\n"
            ),
        )
        zf.writestr(
            "demo/src/routes.py",
            (
                "from fastapi import APIRouter\n"
                "from src.billing import calculate_invoice_total\n"
                'router = APIRouter(prefix="/invoices")\n'
                '@router.post("/quote")\n'
                "def quote_invoice() -> dict:\n"
                '    return {"total": calculate_invoice_total(100.0, 0.1)}\n'
            ),
        )
    return buf.getvalue()


def test_phase6_embeddings_privacy_copilot_and_isolation(
    phase6_client: TestClient,
) -> None:
    headers_a, ws_a, proj_a = _register_and_project(phase6_client, email="ai_a@codemind.dev")
    headers_b, ws_b, _ = _register_and_project(phase6_client, email="ai_b@codemind.dev")

    upload = phase6_client.post(
        f"/api/v1/projects/{proj_a}/repositories/upload",
        headers=headers_a,
        files={"file": ("demo.zip", _sample_repo_zip(), "application/zip")},
        data={"name": "billing-service"},
    )
    assert upload.status_code == 202
    run_id = upload.json()["data"]["analysis_run"]["id"]

    run_detail = phase6_client.get(f"/api/v1/analysis-runs/{run_id}", headers=headers_a)
    assert run_detail.status_code == 200
    stages = {job["stage"]: job["status"] for job in run_detail.json()["data"]["jobs"]}
    assert stages["EMBED"] == "COMPLETED"
    assert run_detail.json()["data"]["coverage_summary"]["ai_indexing"]["chunks_indexed"] >= 2

    # Default AI config has egress disabled
    cfg_get = phase6_client.get(f"/api/v1/workspaces/{ws_a}/ai-config", headers=headers_a)
    assert cfg_get.status_code == 200
    assert cfg_get.json()["data"]["allow_code_egress"] is False
    assert cfg_get.json()["data"]["has_api_key"] is False

    # Cross-tenant user cannot read or update Workspace A AI config
    assert (
        phase6_client.get(f"/api/v1/workspaces/{ws_a}/ai-config", headers=headers_b).status_code
        == 403
    )
    assert (
        phase6_client.put(
            f"/api/v1/workspaces/{ws_a}/ai-config",
            headers=headers_b,
            json={"allow_code_egress": True, "provider": "GEMINI"},
        ).status_code
        == 403
    )

    # Invited DEVELOPER cannot update Workspace AI egress config (WORKSPACE_OWNER+ required)
    add_dev = phase6_client.post(
        f"/api/v1/workspaces/{ws_a}/members",
        headers=headers_a,
        json={"email": "ai_b@codemind.dev", "role": "DEVELOPER"},
    )
    assert add_dev.status_code == 201
    assert (
        phase6_client.put(
            f"/api/v1/workspaces/{ws_a}/ai-config",
            headers=headers_b,
            json={"allow_code_egress": True, "provider": "GEMINI"},
        ).status_code
        == 403
    )

    # Create conversation & verify local grounded mode when egress is disabled
    conv_resp = phase6_client.post(
        f"/api/v1/projects/{proj_a}/conversations",
        headers=headers_a,
        json={"title": "Invoice architecture review", "analysis_run_id": run_id},
    )
    assert conv_resp.status_code == 201
    conv_id = conv_resp.json()["data"]["id"]

    local_msg = phase6_client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        headers=headers_a,
        json={"content": "How is calculate_invoice_total implemented?"},
    )
    assert local_msg.status_code == 201
    local_data = local_msg.json()["data"]
    assert local_data["mode"] == "LOCAL_GROUNDED"
    assert local_data["egress_used"] is False
    assert local_data["assistant_message"]["provider"] == "LOCAL_EXTRACTIVE"
    cited_paths = [c["file_path"] for c in local_data["assistant_message"]["citations"]]
    assert "src/billing.py" in cited_paths

    # Requiring external LLM while egress is disabled must return 403 AI_EGRESS_DISABLED
    blocked = phase6_client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        headers=headers_a,
        json={"content": "Summarize routes", "require_external_llm": True},
    )
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "AI_EGRESS_DISABLED"

    # Owner saves encrypted key + opts into external egress
    raw_secret = "AIzaTestGeminiSecretKey123456"
    cfg_put = phase6_client.put(
        f"/api/v1/workspaces/{ws_a}/ai-config",
        headers=headers_a,
        json={
            "allow_code_egress": True,
            "provider": "GEMINI",
            "model_name": "gemini-2.0-flash",
            "api_key": raw_secret,
        },
    )
    assert cfg_put.status_code == 200
    assert cfg_put.json()["data"]["has_api_key"] is True
    assert cfg_put.json()["data"]["key_hint"] == "AIz****456"
    assert raw_secret not in json.dumps(cfg_put.json())

    def mock_gemini(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {
                                            "answer": (
                                                "`calculate_invoice_total` multiplies subtotal "
                                                "by `1.0 + tax_rate` and rounds to 2 decimals."
                                            ),
                                            "citations": [
                                                {
                                                    "file_path": "src/billing.py",
                                                    "start_line": 1,
                                                    "end_line": 3,
                                                },
                                                {
                                                    "file_path": "hallucinated/ghost.py",
                                                    "start_line": 1,
                                                    "end_line": 10,
                                                },
                                            ],
                                        }
                                    )
                                }
                            ]
                        }
                    }
                ],
                "usageMetadata": {"promptTokenCount": 120, "candidatesTokenCount": 34},
            },
        )

    phase6_client.app.state.ai_http_client = httpx.Client(  # type: ignore[union-attr]
        transport=httpx.MockTransport(mock_gemini)
    )
    ext_msg = phase6_client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        headers=headers_a,
        json={"content": "Explain calculate_invoice_total", "require_external_llm": True},
    )
    assert ext_msg.status_code == 201
    ext_data = ext_msg.json()["data"]
    assert ext_data["mode"] == "EXTERNAL_LLM"
    assert ext_data["egress_used"] is True
    assert ext_data["assistant_message"]["provider"] == "GEMINI"
    assert ext_data["assistant_message"]["prompt_tokens"] == 120
    assert ext_data["assistant_message"]["completion_tokens"] == 34
    assert [c["file_path"] for c in ext_data["assistant_message"]["citations"]] == [
        "src/billing.py"
    ]

    # Conversation detail returns all persisted messages (2 user + 2 assistant)
    detail = phase6_client.get(f"/api/v1/conversations/{conv_id}", headers=headers_a)
    assert detail.status_code == 200
    assert len(detail.json()["data"]["messages"]) == 4

    # Completely unrelated user without workspace membership stays isolated
    headers_c, _, _ = _register_and_project(phase6_client, email="ai_c@codemind.dev")
    assert (
        phase6_client.get(f"/api/v1/conversations/{conv_id}", headers=headers_c).status_code == 403
    )
    assert (
        phase6_client.get(f"/api/v1/workspaces/{ws_b}/ai-config", headers=headers_c).status_code
        == 403
    )
