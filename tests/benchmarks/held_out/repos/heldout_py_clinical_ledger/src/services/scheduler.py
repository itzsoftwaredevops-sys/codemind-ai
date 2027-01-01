"""Clinic slot scheduler (forms deliberate import cycle with triage)."""

from src.services.triage import assign_priority


def next_available_slot(risk_tier: str) -> str:
    """Return target booking window for a computed risk tier."""
    if risk_tier == "HIGH":
        return "TODAY_URGENT"
    if risk_tier == "MODERATE":
        return "WITHIN_48H"
    return "ROUTINE_7D"


def preview_patient_slot(age_years: int, weight_kg: float) -> dict[str, str]:
    """Re-enter triage calculation for batch preview."""
    return assign_priority(age_years, weight_kg, 1, False)
