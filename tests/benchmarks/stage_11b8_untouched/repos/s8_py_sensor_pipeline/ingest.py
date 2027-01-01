"""Batch ingestion helper (forms cycle with calibrate) and safe subprocess check."""

import subprocess

from calibrate import calibrate_reading


def ingest_batch(values: list[float], offset: float) -> list[float]:
    return [calibrate_reading(v, offset) for v in values]


def verify_dump_checksum(dump_path: str) -> str:
    proc = subprocess.run(
        ["sha256sum", dump_path],
        shell=False,
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip()
