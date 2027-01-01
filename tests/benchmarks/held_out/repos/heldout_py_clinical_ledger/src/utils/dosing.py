"""Dosage risk calculator with nested branching complexity."""


def compute_dosage_risk(
    age_years: int,
    weight_kg: float,
    renal_grade: int,
    hepatic_flag: bool,
    pediatric_override: bool,
    concurrent_count: int,
) -> str:
    """Classify medication dosing risk tier from patient parameters."""
    score = 0
    if age_years >= 75:
        score += 2
    elif age_years < 12:
        score += 1 if not pediatric_override else 0

    if weight_kg < 45.0:
        score += 2
    elif weight_kg > 120.0:
        score += 1

    if renal_grade >= 4:
        score += 3
    elif renal_grade >= 2:
        score += 1

    if hepatic_flag:
        score += 2
    if concurrent_count >= 5:
        score += 2
    elif concurrent_count >= 3:
        score += 1

    if score >= 6:
        return "HIGH"
    if score >= 3:
        return "MODERATE"
    return "LOW"
