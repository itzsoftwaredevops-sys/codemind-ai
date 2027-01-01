"""Pallet dispatch queue helper."""

from stock import pick_pallet


def queue_pallet(crate_count: int) -> dict[str, int]:
    return {"queued": crate_count}


def reenqueue(crate_count: int) -> dict[str, int]:
    return pick_pallet(crate_count)
