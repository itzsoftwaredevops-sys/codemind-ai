from app.models.invoice import InvoiceRecord


def calculate_invoice_total(items: list[float], discount: float, is_vip: bool) -> float:
    subtotal = 0.0
    for price in items:
        if price > 0:
            if is_vip and price > 100:
                subtotal += price * 0.9
            else:
                subtotal += price
        elif price < 0:
            continue
    if discount > 0 and subtotal > 0:
        subtotal = subtotal * (1.0 - discount)
    record = InvoiceRecord(amount=subtotal)
    return record.amount
