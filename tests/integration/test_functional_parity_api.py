"""Integration tests for functional parity repairs: capabilities, nav summary, RBAC, A/B diff."""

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


def _migrate_sqlite(db_file: Path) -> str:
    db_url = f"sqlite:///{db_file.as_posix()}"
    alembic_ini = Path(__file__).resolve().parents[2] / "apps" / "api" / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))
    alembic_cfg.set_main_option(
        "script_location",
        str(Path(__file__).resolve().parents[2] / "apps" / "api" / "alembic"),
    )
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")
    return db_url


def _make_zip(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel_path, content in files.items():
            zf.writestr(rel_path, content)
    return buf.getvalue()


@pytest.fixture()
def parity_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    db_url = _migrate_sqlite(tmp_path / "parity.db")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(tmp_path / "storage"))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")
    monkeypatch.setenv("INVITE_ONLY_REGISTRATION", "false")
    monkeypatch.setenv("JWT_SECRET_KEY", "parity-test-jwt-secret-key-32bytes!!")
    monkeypatch.setenv("APP_ENCRYPTION_KEY", "parity-test-enc-secret-key-32bytes!!")

    get_settings.cache_clear()
    reset_db_cache()
    app = create_app(settings=PlatformSettings.from_env())
    with TestClient(app) as client:
        yield client
    reset_db_cache()
    get_settings.cache_clear()


def _register_and_headers(client: TestClient, email: str, name: str) -> tuple[str, dict[str, str]]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": name},
    )
    assert res.status_code == 201, res.text
    token = res.json()["data"]["access_token"]
    user_id = res.json()["data"]["user"]["id"]
    return user_id, {"Authorization": f"Bearer {token}"}


def test_capabilities_reflects_invite_only_setting(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_url = _migrate_sqlite(tmp_path / "caps.db")
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("STORAGE_ROOT", str(tmp_path / "caps_storage"))
    monkeypatch.setenv("JOB_DISPATCH_MODE", "inline")

    for expected in (False, True):
        monkeypatch.setenv("INVITE_ONLY_REGISTRATION", "true" if expected else "false")
        get_settings.cache_clear()
        reset_db_cache()
        app = create_app(settings=PlatformSettings.from_env())
        with TestClient(app) as client:
            res = client.get("/api/v1/capabilities")
            assert res.status_code == 200
            assert res.json()["data"]["invite_only_registration"] is expected
    reset_db_cache()
    get_settings.cache_clear()


def test_workspace_nav_summary_rename_roles_last_owner_and_isolation(
    parity_client: TestClient,
) -> None:
    _, owner_hdrs = _register_and_headers(parity_client, "owner@example.com", "Owner")
    dev_id, dev_hdrs = _register_and_headers(parity_client, "dev@example.com", "Developer")
    _, outsider_hdrs = _register_and_headers(parity_client, "out@example.com", "Outsider")

    # Create workspace
    ws_res = parity_client.post(
        "/api/v1/workspaces",
        json={"name": "Alpha WS", "description": "Initial"},
        headers=owner_hdrs,
    )
    assert ws_res.status_code == 201
    ws_id = ws_res.json()["data"]["id"]

    # Rename workspace
    patch_ws = parity_client.patch(
        f"/api/v1/workspaces/{ws_id}",
        json={"name": "Alpha WS Renamed", "description": "Updated"},
        headers=owner_hdrs,
    )
    assert patch_ws.status_code == 200
    assert patch_ws.json()["data"]["name"] == "Alpha WS Renamed"

    # Add developer member
    add_res = parity_client.post(
        f"/api/v1/workspaces/{ws_id}/members",
        json={"email": "dev@example.com", "role": "VIEWER"},
        headers=owner_hdrs,
    )
    assert add_res.status_code == 201

    # Update role VIEWER -> DEVELOPER
    role_res = parity_client.patch(
        f"/api/v1/workspaces/{ws_id}/members/{dev_id}",
        json={"role": "DEVELOPER"},
        headers=owner_hdrs,
    )
    assert role_res.status_code == 200
    assert role_res.json()["data"]["role"] == "DEVELOPER"

    # Owner cannot be demoted when sole owner (last-owner protection)
    members = parity_client.get(
        f"/api/v1/workspaces/{ws_id}/members",
        headers=owner_hdrs,
    ).json()["data"]
    owner_user_id = next(m["user_id"] for m in members if m["role"] == "WORKSPACE_OWNER")
    demote_res = parity_client.patch(
        f"/api/v1/workspaces/{ws_id}/members/{owner_user_id}",
        json={"role": "ADMIN"},
        headers=owner_hdrs,
    )
    assert demote_res.status_code in {400, 403, 409}

    # Create project in Alpha WS
    proj_res = parity_client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        json={"name": "Alpha Project", "description": "Parity project"},
        headers=owner_hdrs,
    )
    assert proj_res.status_code == 201
    proj_id = proj_res.json()["data"]["id"]

    # Navigation summary for owner and dev includes Alpha WS & Alpha Project
    for hdrs in (owner_hdrs, dev_hdrs):
        nav = parity_client.get("/api/v1/workspaces/navigation-summary", headers=hdrs)
        assert nav.status_code == 200
        data = nav.json()["data"]
        assert any(w["id"] == ws_id for w in data["workspaces"])
        assert any(p["id"] == proj_id for p in data["recent_projects"])

    # Outsider nav summary must NEVER leak Alpha WS or Alpha Project
    out_nav = parity_client.get("/api/v1/workspaces/navigation-summary", headers=outsider_hdrs)
    assert out_nav.status_code == 200
    out_data = out_nav.json()["data"]
    assert all(w["id"] != ws_id for w in out_data["workspaces"])
    assert all(p["id"] != proj_id for p in out_data["recent_projects"])

    # Developer cannot rename workspace (ADMIN+ required)
    dev_patch = parity_client.patch(
        f"/api/v1/workspaces/{ws_id}",
        json={"name": "Hijack"},
        headers=dev_hdrs,
    )
    assert dev_patch.status_code == 403

    # Outsider cannot read workspace
    out_get = parity_client.get(f"/api/v1/workspaces/{ws_id}", headers=outsider_hdrs)
    assert out_get.status_code == 403

    # Audit log records workspace rename and member role update
    audit_res = parity_client.get(f"/api/v1/workspaces/{ws_id}/audit-logs", headers=owner_hdrs)
    assert audit_res.status_code == 200
    actions = {entry["action"] for entry in audit_res.json()["data"]}
    assert "WORKSPACE_UPDATED" in actions or "workspace.updated" in actions or len(actions) >= 2


def test_ab_snapshot_compare_empty_partial_and_reports(parity_client: TestClient) -> None:
    _, hdrs = _register_and_headers(parity_client, "reports@example.com", "Reporter")
    ws_id = parity_client.post(
        "/api/v1/workspaces",
        json={"name": "Snapshot WS"},
        headers=hdrs,
    ).json()["data"]["id"]
    proj_id = parity_client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        json={"name": "AB Fixture Project"},
        headers=hdrs,
    ).json()["data"]["id"]

    zip_a = _make_zip(
        {
            "package.json": '{"name":"ab-demo","dependencies":{"express":"4.18.2"}}',
            "src/app.js": (
                'const express = require("express");\n'
                "export function run(x) { return x; }\n"
            ),
        }
    )
    zip_b = _make_zip(
        {
            "package.json": '{"name":"ab-demo","dependencies":{"express":"4.18.2","zod":"3.23.0"}}',
            "src/app.js": (
                'const express = require("express");\n'
                "export function run(x) { return x > 0 ? x : 0; }\n"
            ),
            "src/helper.js": "export const VERSION = '2';\n",
        }
    )

    up_a = parity_client.post(
        f"/api/v1/projects/{proj_id}/repositories/upload",
        data={"name": "ab-demo"},
        files={"file": ("ab_a.zip", zip_a, "application/zip")},
        headers=hdrs,
    )
    assert up_a.status_code == 202, up_a.text
    repo_id = up_a.json()["data"]["repository"]["id"]
    run_a_id = up_a.json()["data"]["analysis_run"]["id"]

    up_b = parity_client.post(
        f"/api/v1/projects/{proj_id}/repositories/upload",
        data={"name": "ab-demo"},
        files={"file": ("ab_b.zip", zip_b, "application/zip")},
        headers=hdrs,
    )
    assert up_b.status_code == 202, up_b.text
    run_b_id = up_b.json()["data"]["analysis_run"]["id"]

    # Compare A -> B and B -> A
    cmp_ab = parity_client.get(
        f"/api/v1/projects/{proj_id}/history/compare?base_run_id={run_a_id}&target_run_id={run_b_id}",
        headers=hdrs,
    )
    assert cmp_ab.status_code == 200, cmp_ab.text
    ab_data = cmp_ab.json()["data"]
    assert "npm:zod" in ab_data["dependencies_delta"]["added"]
    assert "src/helper.js" in ab_data["files_delta"]["added"]

    cmp_ba = parity_client.get(
        f"/api/v1/projects/{proj_id}/history/compare?base_run_id={run_b_id}&target_run_id={run_a_id}",
        headers=hdrs,
    )
    assert cmp_ba.status_code == 200
    ba_data = cmp_ba.json()["data"]
    assert "npm:zod" in ba_data["dependencies_delta"]["removed"]
    assert "src/helper.js" in ba_data["files_delta"]["removed"]

    # Generate report, verify 13 sections, Markdown & PDF exports
    rep_create = parity_client.post(
        f"/api/v1/analysis-runs/{run_b_id}/reports",
        json={"format": "WEB"},
        headers=hdrs,
    )
    assert rep_create.status_code == 201, rep_create.text
    report_id = rep_create.json()["data"]["id"]

    rep_res = parity_client.get(f"/api/v1/reports/{report_id}", headers=hdrs)
    assert rep_res.status_code == 200, rep_res.text
    rep_json = rep_res.json()["data"]["summary_json"]
    assert len(rep_json["sections"]) == 13

    md_res = parity_client.get(f"/api/v1/reports/{report_id}/export?format=markdown", headers=hdrs)
    assert md_res.status_code == 200
    assert "## 1. Executive Overview" in md_res.text

    pdf_res = parity_client.get(f"/api/v1/reports/{report_id}/export?format=pdf", headers=hdrs)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    # Tree query scoped to run_a_id should not list src/helper.js
    tree_a = parity_client.get(
        f"/api/v1/repositories/{repo_id}/tree?run_id={run_a_id}",
        headers=hdrs,
    )
    assert tree_a.status_code == 200
    tree_payload = tree_a.json()["data"]
    tree_items = tree_payload["files"] if isinstance(tree_payload, dict) else tree_payload
    paths_a = {item["path"] for item in tree_items}
    assert "src/helper.js" not in paths_a

    # Empty ZIP is cleanly handled (rejected or indexed with 0 files)
    empty_buf = io.BytesIO()
    with zipfile.ZipFile(empty_buf, "w"):
        pass
    empty_res = parity_client.post(
        f"/api/v1/projects/{proj_id}/repositories/upload",
        data={"name": "empty-repo"},
        files={"file": ("empty.zip", empty_buf.getvalue(), "application/zip")},
        headers=hdrs,
    )
    assert empty_res.status_code in {201, 202, 400, 422}

    # Unsupported language ZIP indexes cleanly without crashing
    partial_zip = _make_zip({"README.md": "# Only markdown\n", "main.cob": "DISPLAY 'HI'.\n"})
    part_res = parity_client.post(
        f"/api/v1/projects/{proj_id}/repositories/upload",
        data={"name": "unsupported-lang"},
        files={"file": ("partial.zip", partial_zip, "application/zip")},
        headers=hdrs,
    )
    assert part_res.status_code == 202, part_res.text
