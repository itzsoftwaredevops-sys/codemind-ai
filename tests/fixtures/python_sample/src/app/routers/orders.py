from app.services.billing import calculate_invoice_total
from fastapi import APIRouter

router = APIRouter()


@router.get("/orders/{order_id}")
def get_order_total(items: list[float]) -> float:
    return calculate_invoice_total(items, discount=0.1, is_vip=True)
