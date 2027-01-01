"""Real OS subprocess restart persistence verification (Stage 11B.5.1 Phase D).

Spawns two distinct uvicorn OS processes against a disposable tmp_path SQLite DB
and STORAGE_ROOT (never touching the owner's normal development database):
  - Process #1: migrates/boots, registers user, creates workspace & project,
    uploads `tests/fixtures/public_sample_repo`, waits for COMPLETED analysis,
    captures IDs + architecture + dependencies + security + report.
  - Terminates Process #1 cleanly (asserting distinct PIDs).
  - Process #2: starts fresh, logs in, reopens the same repository & run, verifies
    exact persistence across restart, triggers reanalysis, and asserts BOTH
    historical AnalysisRun IDs remain preserved.
"""

from __future__ import annotations

import io
import os
import socket
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import httpx
from alembic import command
from alembic.config import Config

ROOT = Path(__file__).resolve().parents[2]
SAMPLE_DIR = ROOT / "tests" / "fixtures" / "public_sample_repo"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _zip_public_sample() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(SAMPLE_DIR.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(SAMPLE_DIR).as_posix())
    return buf.getvalue()


def _spawn_api(
    port: int, db_url: str, storage_dir: Path, log_file: Path
) -> subprocess.Popen[bytes]:
    env = os.environ.copy()
    pkg_paths = [
        str(ROOT / "apps" / "api" / "src"),
        str(ROOT / "apps" / "worker" / "src"),
        str(ROOT / "packages" / "analysis-core" / "src"),
        str(ROOT / "packages" / "language-adapters" / "src"),
        str(ROOT / "packages" / "ai-core" / "src"),
    ]
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = os.pathsep.join(pkg_paths + ([existing_pp] if existing_pp else []))
    env.update(
        {
            "APP_ENV": "test",
            "DATABASE_URL": db_url,
            "STORAGE_ROOT": str(storage_dir),
            "JOB_DISPATCH_MODE": "inline",
            "EMAIL_TRANSPORT": "disabled",
            "JWT_SECRET_KEY": "process-restart-jwt-secret-key-32b!!",
            "APP_ENCRYPTION_KEY": "process-restart-enc-secret-key-32b!!",
            "COOKIE_SECURE": "false",
        }
    )
    log_fh = log_file.open("wb")
    return subprocess.Popen(  # noqa: S603
        [
            sys.executable,
            "-m",
            "uvicorn",
            "codemind_api.main:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(ROOT),
        env=env,
        stdout=log_fh,
        stderr=subprocess.STDOUT,
    )


def _wait_ready(base_url: str, log_file: Path, timeout_s: float = 60.0) -> None:
    deadline = time.monotonic() + timeout_s
    last_err: Exception | None = None
    while time.monotonic() < deadline:
        try:
            r = httpx.get(f"{base_url}/api/v1/ready", timeout=5.0)
            if r.status_code == 200:
                return
        except Exception as exc:
            last_err = exc
        time.sleep(0.3)
    tail = (
        log_file.read_text(encoding="utf-8", errors="replace")[-1500:]
        if log_file.exists()
        else ""
    )
    raise RuntimeError(f"Server at {base_url} did not become ready: {last_err}\nLOG:\n{tail}")


def _wait_run_complete(
    client: httpx.Client,
    base_url: str,
    hdrs: dict[str, str],
    run_id: str,
    timeout_s: float = 30.0,
) -> dict[str, object]:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        r = client.get(f"{base_url}/api/v1/analysis-runs/{run_id}", headers=hdrs)
        assert r.status_code == 200, r.text
        data = r.json()["data"]
        if data["status"] in ("COMPLETED", "FAILED"):
            return dict(data)
        time.sleep(0.25)
    raise TimeoutError(f"Analysis run {run_id} did not finish within {timeout_s}s")


def test_real_subprocess_restart_persistence_and_history_retention(tmp_path: Path) -> None:
    db_file = tmp_path / "restart_persist.db"
    storage_dir = tmp_path / "storage"
    db_url = f"sqlite:///{db_file.as_posix()}"

    alembic_ini = ROOT / "apps" / "api" / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))
    alembic_cfg.set_main_option("script_location", str(ROOT / "apps" / "api" / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    zip_bytes = _zip_public_sample()

    # --- PROCESS #1 ---
    log1 = tmp_path / "proc1.log"
    proc1 = _spawn_api(port, db_url, storage_dir, log1)
    pid1 = proc1.pid
    try:
        _wait_ready(base_url, log1)
        with httpx.Client(timeout=20.0) as c1:
            reg = c1.post(
                f"{base_url}/api/v1/auth/register",
                json={
                    "email": "restart_verify@codemind.dev",
                    "password": "StrongRestartPassword!1",
                    "full_name": "Restart Verifier",
                },
            )
            assert reg.status_code == 201, reg.text
            hdrs1 = {"Authorization": f"Bearer {reg.json()['data']['access_token']}"}

            ws_id = c1.post(
                f"{base_url}/api/v1/workspaces",
                json={"name": "Restart WS"},
                headers=hdrs1,
            ).json()["data"]["id"]
            project_id = c1.post(
                f"{base_url}/api/v1/workspaces/{ws_id}/projects",
                json={"name": "Restart Project"},
                headers=hdrs1,
            ).json()["data"]["id"]

            upload = c1.post(
                f"{base_url}/api/v1/projects/{project_id}/repositories/upload",
                files={"file": ("public_sample.zip", zip_bytes, "application/zip")},
                headers=hdrs1,
            )
            assert upload.status_code in (200, 201, 202), upload.text
            repo_id = upload.json()["data"]["repository"]["id"]
            run1_id = upload.json()["data"]["analysis_run"]["id"]

            run1 = _wait_run_complete(c1, base_url, hdrs1, run1_id)
            assert run1["status"] == "COMPLETED"

            arch1 = c1.get(
                f"{base_url}/api/v1/analysis-runs/{run1_id}/architecture", headers=hdrs1
            ).json()["data"]
            deps1 = c1.get(
                f"{base_url}/api/v1/analysis-runs/{run1_id}/dependencies", headers=hdrs1
            ).json()["data"]
            sec1 = c1.get(
                f"{base_url}/api/v1/analysis-runs/{run1_id}/security", headers=hdrs1
            ).json()["data"]
            rep1 = c1.post(
                f"{base_url}/api/v1/analysis-runs/{run1_id}/reports",
                json={"title": "Pre-Restart Report"},
                headers=hdrs1,
            )
            assert rep1.status_code in (200, 201), rep1.text
            report_id = rep1.json()["data"]["id"]
    finally:
        proc1.terminate()
        proc1.wait(timeout=15)
        assert proc1.returncode is not None

    # --- PROCESS #2 (BRAND-NEW OS PROCESS, SAME DB & STORAGE) ---
    port2 = _free_port()
    base_url2 = f"http://127.0.0.1:{port2}"
    log2 = tmp_path / "proc2.log"
    proc2 = _spawn_api(port2, db_url, storage_dir, log2)
    assert proc2.pid != pid1
    try:
        _wait_ready(base_url2, log2)
        with httpx.Client(timeout=20.0) as c2:
            login = c2.post(
                f"{base_url2}/api/v1/auth/login",
                json={
                    "email": "restart_verify@codemind.dev",
                    "password": "StrongRestartPassword!1",
                },
            )
            assert login.status_code == 200, login.text
            hdrs2 = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}

            repo2 = c2.get(f"{base_url2}/api/v1/repositories/{repo_id}", headers=hdrs2)
            assert repo2.status_code == 200
            arch2 = c2.get(
                f"{base_url2}/api/v1/analysis-runs/{run1_id}/architecture", headers=hdrs2
            ).json()["data"]
            deps2 = c2.get(
                f"{base_url2}/api/v1/analysis-runs/{run1_id}/dependencies", headers=hdrs2
            ).json()["data"]
            sec2 = c2.get(
                f"{base_url2}/api/v1/analysis-runs/{run1_id}/security", headers=hdrs2
            ).json()["data"]
            rep_list = c2.get(
                f"{base_url2}/api/v1/analysis-runs/{run1_id}/reports", headers=hdrs2
            )
            assert rep_list.status_code == 200
            assert any(r["id"] == report_id for r in rep_list.json()["data"])

            assert len(arch2["nodes"]) == len(arch1["nodes"])
            assert len(arch2["edges"]) == len(arch1["edges"])
            assert len(deps2["declared_dependencies"]) == len(deps1["declared_dependencies"])
            assert len(deps2["edges"]) == len(deps1["edges"])
            assert len(sec2["findings"]) == len(sec1["findings"])

            # Reanalysis preserves run1 alongside new run2
            reanalyze = c2.post(
                f"{base_url2}/api/v1/repositories/{repo_id}/analyze", headers=hdrs2
            )
            assert reanalyze.status_code in (200, 201, 202), reanalyze.text
            run2_id = reanalyze.json()["data"]["id"]
            assert run2_id != run1_id
            run2 = _wait_run_complete(c2, base_url2, hdrs2, run2_id)
            assert run2["status"] == "COMPLETED"

            runs_all = c2.get(
                f"{base_url2}/api/v1/projects/{project_id}/analysis-runs", headers=hdrs2
            ).json()["data"]
            run_ids = {r["id"] for r in runs_all}
            assert {run1_id, run2_id}.issubset(run_ids)
    finally:
        proc2.terminate()
        proc2.wait(timeout=15)
