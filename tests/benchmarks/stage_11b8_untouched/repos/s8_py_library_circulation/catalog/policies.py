"""Late-fee and renewal eligibility rules for library circulation."""


def calculate_overdue_fine(days_late: int, member_tier: str, waived: bool) -> float:
    if waived or days_late <= 0:
        return 0.0
    daily_rate = 0.25 if member_tier == "STUDENT" else 0.75
    raw_fine = days_late * daily_rate
    return min(raw_fine, 25.0)


def can_renew_loan(active_holds: int, renewals_used: int, is_overdue: bool) -> bool:
    if active_holds > 0 or is_overdue:
        return False
    return renewals_used < 2
