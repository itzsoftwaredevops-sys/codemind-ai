"""Integration & security tests for Phase 1 API, Alembic migrations, Auth, RBAC, and Tenancy."""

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


@pytest.fixture()
def api_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    """Spin up FastAPI app backed by a freshly migrated temporary SQLite database."""
    db_file = tmp_path / "phase1_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "integration-test-jwt-secret-key-32bytes")
    monkeypatch.setenv("DEV_EXPOSE_AUTH_TOKENS", "true")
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


def _register_user(
    client: TestClient,
    *,
    email: str,
    password: str = "SecurePass!123",
    full_name: str = "Test Engineer",
) -> dict[str, object]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": full_name},
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["success"] is True
    return body["data"]  # type: ignore[no-any-return]


def test_health_and_capabilities(api_client: TestClient) -> None:
    health = api_client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["data"]["database"] == "ok"

    caps = api_client.get("/api/v1/capabilities")
    assert caps.status_code == 200
    assert caps.json()["data"]["analysis_engine_active"] is False


def test_auth_lifecycle_verify_refresh_reset_logout(api_client: TestClient) -> None:
    reg = _register_user(api_client, email="alice@codemind.dev", full_name="Alice Engineer")
    token_a = str(reg["access_token"])
    verify_tok = str(reg["dev_verification_token"])
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # Duplicate email rejected
    dup = api_client.post(
        "/api/v1/auth/register",
        json={"email": "alice@codemind.dev", "password": "SecurePass!123", "full_name": "Dup"},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"

    # Verify email once, reject reuse
    ver1 = api_client.post("/api/v1/auth/verify-email", json={"token": verify_tok})
    assert ver1.status_code == 200
    ver2 = api_client.post("/api/v1/auth/verify-email", json={"token": verify_tok})
    assert ver2.status_code == 400

    # Profile read & update
    me = api_client.get("/api/v1/users/me", headers=headers_a)
    assert me.status_code == 200
    assert me.json()["data"]["is_verified"] is True

    upd = api_client.patch(
        "/api/v1/users/me",
        headers=headers_a,
        json={"full_name": "Alice Principal"},
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["full_name"] == "Alice Principal"

    # Password reset revokes old sessions
    reset_req = api_client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "alice@codemind.dev"},
    )
    assert reset_req.status_code == 200
    reset_tok = reset_req.json()["data"]["dev_token"]
    assert reset_tok

    reset_conf = api_client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_tok, "new_password": "NewSecurePass!456"},
    )
    assert reset_conf.status_code == 200

    # Old bearer token is revoked
    revoked_me = api_client.get("/api/v1/users/me", headers=headers_a)
    assert revoked_me.status_code == 401
    assert revoked_me.json()["error"]["code"] == "SESSION_EXPIRED"

    # Login with old password fails; new password succeeds
    bad_login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "alice@codemind.dev", "password": "SecurePass!123"},
    )
    assert bad_login.status_code == 401

    good_login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "alice@codemind.dev", "password": "NewSecurePass!456"},
    )
    assert good_login.status_code == 200
    new_token = good_login.json()["data"]["access_token"]

    # Logout revokes session
    logout_res = api_client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {new_token}"},
    )
    assert logout_res.status_code == 200

    after_logout = api_client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {new_token}"},
    )
    assert after_logout.status_code == 401


def test_cookie_csrf_enforcement(api_client: TestClient) -> None:
    _register_user(api_client, email="csrf@codemind.dev", full_name="CSRF User")
    # Cookies are stored on api_client automatically; unsafe POST without X-CSRF-Token fails
    no_csrf = api_client.post("/api/v1/workspaces", json={"name": "Blocked Workspace"})
    assert no_csrf.status_code == 403
    assert no_csrf.json()["error"]["code"] == "CSRF_VALIDATION_FAILED"

    csrf_cookie = api_client.cookies.get("codemind_csrf_token")
    assert csrf_cookie
    with_csrf = api_client.post(
        "/api/v1/workspaces",
        json={"name": "Allowed Workspace"},
        headers={"X-CSRF-Token": csrf_cookie},
    )
    assert with_csrf.status_code == 201
    assert with_csrf.json()["data"]["name"] == "Allowed Workspace"


def test_tenant_isolation_and_rbac_enforcement(api_client: TestClient) -> None:
    alice = _register_user(api_client, email="owner@codemind.dev", full_name="Alice Owner")
    alice_headers = {"Authorization": f"Bearer {alice['access_token']}"}

    # Clear cookies on shared TestClient before registering Bob, then use Bearer headers
    api_client.cookies.clear()
    bob = _register_user(api_client, email="bob@codemind.dev", full_name="Bob Collaborator")
    bob_headers = {"Authorization": f"Bearer {bob['access_token']}"}
    bob_id = str(bob["user"]["id"])  # type: ignore[index]

    # Alice creates workspace and project
    ws_res = api_client.post(
        "/api/v1/workspaces",
        headers=alice_headers,
        json={"name": "Core Platform", "description": "Tenant A workspace"},
    )
    assert ws_res.status_code == 201
    ws_id = ws_res.json()["data"]["id"]

    proj_res = api_client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        headers=alice_headers,
        json={"name": "Legacy Billing API", "description": "Python FastAPI service"},
    )
    assert proj_res.status_code == 201
    proj_id = proj_res.json()["data"]["id"]

    # Bob is NOT a member -> cross-tenant isolation enforced on every route
    assert api_client.get(f"/api/v1/workspaces/{ws_id}", headers=bob_headers).status_code == 403
    assert (
        api_client.get(f"/api/v1/workspaces/{ws_id}/projects", headers=bob_headers).status_code
        == 403
    )
    assert api_client.get(f"/api/v1/projects/{proj_id}", headers=bob_headers).status_code == 403
    assert (
        api_client.patch(
            f"/api/v1/projects/{proj_id}",
            headers=bob_headers,
            json={"name": "Tampered"},
        ).status_code
        == 403
    )
    assert (
        api_client.delete(f"/api/v1/projects/{proj_id}", headers=bob_headers).status_code == 403
    )

    # Alice adds Bob as VIEWER
    add_viewer = api_client.post(
        f"/api/v1/workspaces/{ws_id}/members",
        headers=alice_headers,
        json={"email": "bob@codemind.dev", "role": "VIEWER"},
    )
    assert add_viewer.status_code == 201

    # VIEWER can read project and history, cannot mutate
    assert api_client.get(f"/api/v1/projects/{proj_id}", headers=bob_headers).status_code == 200
    assert (
        api_client.get(f"/api/v1/projects/{proj_id}/history", headers=bob_headers).status_code
        == 200
    )
    assert (
        api_client.post(
            f"/api/v1/workspaces/{ws_id}/projects",
            headers=bob_headers,
            json={"name": "Viewer Blocked"},
        ).status_code
        == 403
    )

    # Promote Bob to DEVELOPER -> can create/rename/archive, cannot delete or manage members
    promote_dev = api_client.patch(
        f"/api/v1/workspaces/{ws_id}/members/{bob_id}",
        headers=alice_headers,
        json={"role": "DEVELOPER"},
    )
    assert promote_dev.status_code == 200

    rename_res = api_client.patch(
        f"/api/v1/projects/{proj_id}",
        headers=bob_headers,
        json={"name": "Billing API v2", "status": "ARCHIVED"},
    )
    assert rename_res.status_code == 200
    assert rename_res.json()["data"]["status"] == "ARCHIVED"
    assert (
        api_client.delete(f"/api/v1/projects/{proj_id}", headers=bob_headers).status_code == 403
    )

    # Promote Bob to ADMIN -> can delete project, cannot toggle owner-only AI sharing policy
    promote_admin = api_client.patch(
        f"/api/v1/workspaces/{ws_id}/members/{bob_id}",
        headers=alice_headers,
        json={"role": "ADMIN"},
    )
    assert promote_admin.status_code == 200
    assert (
        api_client.patch(
            f"/api/v1/workspaces/{ws_id}",
            headers=bob_headers,
            json={"ai_sharing_enabled": True},
        ).status_code
        == 403
    )
    assert api_client.delete(f"/api/v1/projects/{proj_id}", headers=bob_headers).status_code == 200
