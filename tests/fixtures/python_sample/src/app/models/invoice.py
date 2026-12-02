from dataclasses import dataclass

from app.services.billing import calculate_invoice_total


@dataclass
class InvoiceRecord:
    amount: float

    def recompute(self, items: list[float]) -> float:
        return calculate_invoice_total(items, discount=0.0, is_vip=False)
