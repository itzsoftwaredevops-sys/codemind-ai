"""Live read-only verification of CODEMIND AI's public GitHub REST & zipball connector.

Exercises the actual FastAPI application (`create_app`), Alembic migrations (0001-0008),
real `GitHubConnector` (no mock transport), `codeload.github.com` zipball retrieval,
`safe_extract_zip`, full static/security/intelligence/report pipeline, simulated app restart,
reanalysis, and duplicate import behavior against a permitted public repository.

Read-only, zero credentials printed, zero remote mutations, NGN 0 cost.
Usage:
    .\\.venv\\Scripts\\python.exe scripts/verify_live_github.py
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for _pkg_src in (
    ROOT / "packages" / "language-adapters" / "src",
    ROOT / "packages" / "analysis-core" / "src",
    ROOT / "packages" / "ai-core" / "src",
    ROOT / "apps" / "worker" / "src",
    ROOT / "apps" / "api" / "src",
):
    if str(_pkg_src) not in sys.path:
        sys.path.insert(0, str(_pkg_src))

import httpx  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from codemind_api.config import PlatformSettings, get_settings  # noqa: E402
from codemind_api.database import reset_db_cache  # noqa: E402
from codemind_api.main import create_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

DEFAULT_REPO_URL = "https://github.com/itzsoftwaredevops-sys/codemind-ai"
DEFAULT_REF = "ecccc5723230e5d91c8ab9f8df2f6edc87b14bde"


def _migrate_sqlite(db_file: Path) -> str:
    db_url = f"sqlite:///{db_file.as_posix()}"
    alembic_ini = ROOT / "apps" / "api" / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))
    alembic_cfg.set_main_option("script_location", str(ROOT / "apps" / "api" / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")
    return db_url


def _configure_env(db_url: str, storage_dir: Path) -> None:
    os.environ["APP_ENV"] = "test"
    os.environ["DEV_EXPOSE_AUTH_TOKENS"] = "true"
    os.environ["DATABASE_URL"] = db_url
    os.environ["STORAGE_ROOT"] = str(storage_dir)
    os.environ["JOB_DISPATCH_MODE"] = "inline"
    os.environ["EMAIL_TRANSPORT"] = "disabled"
    os.environ["JWT_SECRET_KEY"] = secrets.token_urlsafe(32)
    os.environ["APP_ENCRYPTION_KEY"] = secrets.token_urlsafe(32)
    os.environ["COOKIE_SECURE"] = "false"
    get_settings.cache_clear()
    reset_db_cache()


def run_verification(*, repo_url: str, ref: str) -> dict[str, Any]:
    token_env = os.environ.get("GITHUB_TOKEN", "").strip() or None
    auth_mode = "authenticated_pat" if token_env else "public_unauthenticated"
    tmp_dir = Path(tempfile.mkdtemp(prefix="codemind_live_gh_"))
    db_file = tmp_dir / "live_github.db"
    storage_dir = tmp_dir / "storage"
    results: dict[str, Any] = {
        "repo_url": repo_url,
        "requested_ref": ref,
        "auth_mode": auth_mode,
        "checks": {},
    }

    try:
        t_start = time.perf_counter()
        db_url = _migrate_sqlite(db_file)
        _configure_env(db_url, storage_dir)

        # Observe current GitHub REST rate-limit headers (read-only, zero credentials printed)
        rl_headers: dict[str, str] = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "CODEMIND-AI-Ingestion/0.2",
        }
        if token_env:
            rl_headers["Authorization"] = f"Bearer {token_env}"
        try:
            with httpx.Client(timeout=15.0) as rl_client:
                rl_resp = rl_client.get("https://api.github.com/rate_limit", headers=rl_headers)
                if rl_resp.status_code == 200:
                    core = rl_resp.json().get("resources", {}).get("core", {})
                    results["rate_limit_before"] = {
                        "limit": core.get("limit"),
                        "remaining": core.get("remaining"),
                        "used": core.get("used"),
                    }
        except httpx.HTTPError as exc:
            results["rate_limit_before"] = {"error": str(exc)}

        app = create_app(settings=PlatformSettings.from_env())
        with TestClient(app) as client:
            reg = client.post(
                "/api/v1/auth/register",
                json={
                    "email": "gh_verify@codemind.dev",
                    "password": "StrongVerifyPassword!2026",
                    "full_name": "GitHub Live Verifier",
                },
            )
            assert reg.status_code == 201, reg.text
            access_token = reg.json()["data"]["access_token"]
            hdrs = {"Authorization": f"Bearer {access_token}"}

            ws = client.post(
                "/api/v1/workspaces",
                json={"name": "Live GitHub Verification WS"},
                headers=hdrs,
            )
            assert ws.status_code == 201, ws.text
            ws_id = ws.json()["data"]["id"]

            proj = client.post(
                f"/api/v1/workspaces/{ws_id}/projects",
                json={"name": "CODEMIND Public Snapshot"},
                headers=hdrs,
            )
            assert proj.status_code == 201, proj.text
            project_id = proj.json()["data"]["id"]

            # 1-3: Inspect metadata & branches
            t0 = time.perf_counter()
            inspect_payload: dict[str, Any] = {"repo_url": repo_url}
            if token_env:
                inspect_payload["github_token"] = token_env
            inspect = client.post("/api/v1/github/inspect", json=inspect_payload, headers=hdrs)
            inspect_ms = round((time.perf_counter() - t0) * 1000, 1)
            assert inspect.status_code == 200, inspect.text
            idata = inspect.json()["data"]
            results["checks"]["inspect"] = {
                "status_code": inspect.status_code,
                "duration_ms": inspect_ms,
                "full_name": idata["full_name"],
                "default_branch": idata["default_branch"],
                "is_private": idata["is_private"],
                "html_url": idata["html_url"],
                "branch_count": len(idata["branches"]),
                "branch_names": [b["name"] for b in idata["branches"]],
            }

            # 4-8: Connect GitHub repo at deterministic commit SHA & run full inline pipeline
            t1 = time.perf_counter()
            connect_payload: dict[str, Any] = {"repo_url": repo_url, "branch": ref}
            if token_env:
                connect_payload["github_token"] = token_env
            conn_resp = client.post(
                f"/api/v1/projects/{project_id}/repositories/github",
                json=connect_payload,
                headers=hdrs,
            )
            connect_ms = round((time.perf_counter() - t1) * 1000, 1)
            assert conn_resp.status_code in (200, 201, 202), conn_resp.text
            cdata = conn_resp.json()["data"]
            repo_id = cdata["repository"]["id"]
            run_id = cdata["analysis_run"]["id"]

            run_resp = client.get(f"/api/v1/analysis-runs/{run_id}", headers=hdrs)
            assert run_resp.status_code == 200, run_resp.text
            rdata = run_resp.json()["data"]
            results["checks"]["connect_and_ingest"] = {
                "status_code": conn_resp.status_code,
                "duration_ms": connect_ms,
                "repository_id": repo_id,
                "analysis_run_id": run_id,
                "run_status": rdata["status"],
                "error_message": rdata.get("error_message"),
                "commit_id_persisted": bool(rdata.get("commit_id")),
                "stages": [(j["stage"], j["status"]) for j in rdata.get("jobs", [])],
                "detected_languages": [
                    {
                        "language": dl["language"],
                        "tier": dl["support_tier"],
                        "files": dl["file_count"],
                        "frameworks": dl["frameworks"],
                    }
                    for dl in rdata.get("detected_languages", [])
                ],
                "coverage_summary": rdata.get("coverage_summary", {}),
            }

            if rdata["status"] != "COMPLETED":
                results["overall_status"] = "FAILED_RUN"
                return results

            # 9-12: Architecture, dependencies, findings, nav summary, explorer
            arch = client.get(f"/api/v1/analysis-runs/{run_id}/architecture", headers=hdrs)
            deps = client.get(f"/api/v1/analysis-runs/{run_id}/dependencies", headers=hdrs)
            sec = client.get(f"/api/v1/analysis-runs/{run_id}/security", headers=hdrs)
            debt = client.get(f"/api/v1/analysis-runs/{run_id}/technical-debt", headers=hdrs)
            apis = client.get(f"/api/v1/analysis-runs/{run_id}/api-endpoints", headers=hdrs)
            dbs = client.get(f"/api/v1/analysis-runs/{run_id}/database-schema", headers=hdrs)
            nav = client.get("/api/v1/workspaces/navigation-summary", headers=hdrs)
            tree = client.get(f"/api/v1/repositories/{repo_id}/tree?run_id={run_id}", headers=hdrs)
            assert all(r.status_code == 200 for r in (arch, deps, sec, debt, apis, dbs, nav, tree))

            tree_items = tree.json()["data"]
            sample_file = next((f for f in tree_items if not f["is_binary"]), None)
            preview_ok = False
            preview_path = None
            if sample_file is not None:
                preview_path = sample_file["path"]
                fc = client.get(
                    f"/api/v1/repositories/{repo_id}/files/{sample_file['id']}/content",
                    headers=hdrs,
                )
                preview_ok = fc.status_code == 200 and len(fc.json()["data"]["content"]) > 0

            arch_data = arch.json()["data"]
            deps_data = deps.json()["data"]
            sec_data = sec.json()["data"]
            results["checks"]["intelligence"] = {
                "architecture_nodes": len(arch_data.get("nodes", [])),
                "architecture_edges": len(arch_data.get("edges", [])),
                "declared_dependencies": len(deps_data.get("declared_dependencies", [])),
                "dependency_nodes": len(deps_data.get("nodes", [])),
                "dependency_edges": len(deps_data.get("edges", [])),
                "circular_dependencies": len(deps_data.get("circular_dependencies", [])),
                "max_dependency_depth": deps_data.get("max_dependency_depth", 0),
                "coupling_hotspots": len(deps_data.get("coupling_hotspots", [])),
                "security_findings": len(sec_data.get("findings", [])),
                "scanner_statuses": [
                    {"scanner": s.get("scanner"), "status": s.get("status")}
                    for s in sec_data.get("scanners", [])
                    if isinstance(s, dict)
                ],
                "technical_debt_items": len(debt.json()["data"].get("items", [])),
                "api_endpoints": len(apis.json()["data"].get("endpoints", [])),
                "db_entities": len(dbs.json()["data"].get("entities", [])),
                "db_relationships": len(dbs.json()["data"].get("relationships", [])),
                "indexed_tree_count": len(tree_items),
                "sample_file_preview_ok": preview_ok,
                "sample_file_path": preview_path,
                "nav_summary_recent_runs": len(nav.json()["data"].get("recent_runs", [])),
            }

        # 13: Simulated application restart (fresh engine, session factory, and TestClient)
        reset_db_cache()
        get_settings.cache_clear()
        app_restarted = create_app(settings=PlatformSettings.from_env())
        with TestClient(app_restarted) as client2:
            login2 = client2.post(
                "/api/v1/auth/login",
                json={
                    "email": "gh_verify@codemind.dev",
                    "password": "StrongVerifyPassword!2026",
                },
            )
            assert login2.status_code == 200, login2.text
            hdrs2 = {"Authorization": f"Bearer {login2.json()['data']['access_token']}"}
            reopen_repo = client2.get(f"/api/v1/repositories/{repo_id}", headers=hdrs2)
            reopen_tree = client2.get(
                f"/api/v1/repositories/{repo_id}/tree?run_id={run_id}", headers=hdrs2
            )
            assert reopen_repo.status_code == 200 and reopen_tree.status_code == 200
            results["checks"]["restart_persistence"] = {
                "repo_reopened": reopen_repo.status_code == 200,
                "tree_count_after_restart": len(reopen_tree.json()["data"]),
                "matches_pre_restart": len(reopen_tree.json()["data"]) == len(tree_items),
            }

            # 14: Reanalysis behavior
            t2 = time.perf_counter()
            reanalyze = client2.post(
                f"/api/v1/repositories/{repo_id}/analyze", headers=hdrs2
            )
            reanalyze_ms = round((time.perf_counter() - t2) * 1000, 1)
            assert reanalyze.status_code in (200, 201, 202), reanalyze.text
            re_run_id = reanalyze.json()["data"]["id"]
            re_run_detail = client2.get(f"/api/v1/analysis-runs/{re_run_id}", headers=hdrs2)
            assert re_run_detail.status_code == 200
            results["checks"]["reanalysis"] = {
                "status_code": reanalyze.status_code,
                "duration_ms": reanalyze_ms,
                "new_run_id": re_run_id,
                "distinct_from_first": re_run_id != run_id,
                "status": re_run_detail.json()["data"]["status"],
            }

            # 15: Duplicate import handling (record actual observed behavior honestly)
            dup_resp = client2.post(
                f"/api/v1/projects/{project_id}/repositories/github",
                json=connect_payload,
                headers=hdrs2,
            )
            dup_data: dict[str, Any] = {"status_code": dup_resp.status_code}
            if dup_resp.status_code in (200, 201, 202):
                dup_repo_id = dup_resp.json()["data"]["repository"]["id"]
                dup_data["duplicate_repo_id"] = dup_repo_id
                dup_data["behavior"] = (
                    "created_new_repository_record"
                    if dup_repo_id != repo_id
                    else "reused_existing_repository_record"
                )
            else:
                dup_data["behavior"] = "rejected_duplicate"
            results["checks"]["duplicate_import"] = dup_data

        with httpx.Client(timeout=15.0) as rl_client2:
            rl_resp2 = rl_client2.get("https://api.github.com/rate_limit", headers=rl_headers)
            if rl_resp2.status_code == 200:
                core2 = rl_resp2.json().get("resources", {}).get("core", {})
                results["rate_limit_after"] = {
                    "limit": core2.get("limit"),
                    "remaining": core2.get("remaining"),
                    "used": core2.get("used"),
                }

        results["total_duration_seconds"] = round(time.perf_counter() - t_start, 2)
        results["overall_status"] = "PASS"
        return results
    finally:
        reset_db_cache()
        get_settings.cache_clear()
        shutil.rmtree(tmp_dir, ignore_errors=True)
        results["temp_cleaned"] = not tmp_dir.exists()


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify live read-only GitHub integration.")
    parser.add_argument("--repo-url", default=DEFAULT_REPO_URL)
    parser.add_argument("--ref", default=DEFAULT_REF)
    args = parser.parse_args()
    out = run_verification(repo_url=args.repo_url, ref=args.ref)
    print(json.dumps(out, indent=2))
    return 0 if out.get("overall_status") == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
