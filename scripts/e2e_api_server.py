"""Dedicated live FastAPI server harness for Playwright E2E tests."""

from __future__ import annotations

import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    for rel_src in (
        "apps/api/src",
        "apps/worker/src",
        "packages/analysis-core/src",
        "packages/language-adapters/src",
        "packages/ai-core/src",
    ):
        src_path = str(root / rel_src)
        if src_path not in sys.path:
            sys.path.insert(0, src_path)

    import uvicorn
    from alembic import command
    from alembic.config import Config

    tmp_dir = Path(tempfile.mkdtemp(prefix="codemind_e2e_"))
    atexit.register(lambda: shutil.rmtree(tmp_dir, ignore_errors=True))

    db_file = tmp_dir / "e2e.db"
    storage_dir = tmp_dir / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)
    db_url = f"sqlite:///{db_file.as_posix()}"

    port = int(os.environ.get("E2E_API_PORT", "8100"))
    web_port = int(os.environ.get("E2E_WEB_PORT", "3100"))

    env_overrides = {
        "APP_ENV": "development",
        "DEV_EXPOSE_AUTH_TOKENS": "true",
        "DATABASE_URL": db_url,
        "STORAGE_ROOT": str(storage_dir),
        "JOB_DISPATCH_MODE": "inline",
        "CORS_ORIGINS": f"http://localhost:{web_port},http://127.0.0.1:{web_port}",
        "COOKIE_SECURE": "false",
        "JWT_SECRET_KEY": "codemind-playwright-e2e-jwt-secret-key-32b",
        "APP_ENCRYPTION_KEY": "codemind-playwright-e2e-encryption-key-32b",
        "AUTH_LOGIN_MAX_ATTEMPTS": "100",
        "AUTH_REGISTER_MAX_ATTEMPTS": "100",
        "AUTH_RESET_MAX_ATTEMPTS": "20",
    }
    for k, v in env_overrides.items():
        os.environ[k] = v

    alembic_ini = root / "apps" / "api" / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))
    alembic_cfg.set_main_option("script_location", str(root / "apps" / "api" / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    from codemind_api.config import get_settings
    from codemind_api.database import reset_db_cache

    get_settings.cache_clear()
    reset_db_cache()

    uvicorn.run("codemind_api.main:app", host="localhost", port=port, log_level="warning")


if __name__ == "__main__":
    main()
