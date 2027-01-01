"""Triage prioritization service (forms deliberate import cycle with scheduler)."""

from src.services.scheduler import next_available_slot
from src.utils.dosing import compute_dosage_risk


def assign_priority(
    age_years: int,
    weight_kg: float,
    renal_grade: int,
    hepatic_flag: bool,
) -> dict[str, str]:
    """Compute risk tier and reserve a follow-up slot."""
    tier = compute_dosage_risk(age_years, weight_kg, renal_grade, hepatic_flag, False, 2)
    slot = next_available_slot(tier)
    return {"risk_tier": tier, "slot": slot}
