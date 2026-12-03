from src.models import Invoice


def compute_discount(amount: float, vip: bool, tier: str, region: str) -> float:
    if amount > 1000:
        if vip:
            if tier == "PLATINUM":
                if region == "EU":
                    return amount * 0.70
                return amount * 0.75
            return amount * 0.85
        return amount * 0.90
    elif amount > 200:
        if vip or tier == "GOLD":
            return amount * 0.94
    return amount


def summarize_invoice_model() -> str:
    return Invoice.__name__
