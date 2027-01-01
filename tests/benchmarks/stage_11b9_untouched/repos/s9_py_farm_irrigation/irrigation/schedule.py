"""Water budget rules for irrigation scheduling."""

def compute_daily_liters(moisture_pct: float, hectares: float) -> float:
    if moisture_pct >= 60.0:
        return 0.0
    deficit = max(0.0, 60.0 - moisture_pct)
    return round(deficit * hectares * 120.0, 2)
