"""Safe subprocess helper (clean negative security control)."""

import subprocess


def verify_checksum_safe(file_path: str) -> str:
    """Execute sha256sum safely with shell=False and explicit argument list."""
    proc = subprocess.run(
        ["sha256sum", file_path],
        shell=False,
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip()
