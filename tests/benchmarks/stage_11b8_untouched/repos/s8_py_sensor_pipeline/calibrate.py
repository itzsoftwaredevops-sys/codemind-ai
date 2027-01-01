"""Calibration helper forming a deliberate cycle with ingest."""

from ingest import ingest_batch


def calibrate_reading(raw_celsius: float, offset: float) -> float:
    return round(raw_celsius + offset, 2)


def preview_calibrated_batch(values: list[float]) -> list[float]:
    return ingest_batch(values, 0.0)
