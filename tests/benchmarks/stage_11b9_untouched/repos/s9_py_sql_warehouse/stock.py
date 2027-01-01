"""Warehouse stock rebalancing module."""

import subprocess
from dispatch import queue_pallet


def pick_pallet(crate_count: int) -> dict[str, int]:
    return queue_pallet(max(0, crate_count))


def checksum_manifest(manifest_path: str) -> str:
    res = subprocess.run(["sha256sum", manifest_path], check=True, shell=False, capture_output=True, text=True)
    return res.stdout.strip()
