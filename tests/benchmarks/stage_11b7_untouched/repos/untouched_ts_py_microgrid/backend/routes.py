"""FastAPI telemetry router with safe subprocess control."""

import subprocess

from fastapi import APIRouter

from backend.models import Substation

telemetry_router = APIRouter(prefix="/telemetry")


@telemetry_router.get("/readings")
def list_readings() -> dict[str, object]:
    """Return telemetry table metadata."""
    return {"table": Substation.__tablename__, "readings": []}


def check_firmware_hash(path: str) -> str:
    """Clean negative security control (shell=False, explicit args)."""
    proc = subprocess.run(
        ["sha256sum", path],
        shell=False,
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip()
